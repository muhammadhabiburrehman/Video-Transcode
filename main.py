
from fastapi import FastAPI, Request, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
import os
import shutil
import asyncio
import json
import uuid


app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Configuration
SECRET_KEY = "your-secret-key"  # Change this in production!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# OAuth2PasswordBearer for handling token in headers
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Hardcoded users (for this assessment)
USERS = {
    "user1": {"username": "user1", "password": "password1", "roles": ["user"]},
    "admin": {"username": "admin", "password": "adminpassword", "roles": ["admin"]},
}

# Directory for storing videos and metadata
VIDEO_DIR = "data/videos"
METADATA_FILE = "data/metadata.json"

os.makedirs(VIDEO_DIR, exist_ok=True)
if not os.path.exists(METADATA_FILE):
    with open(METADATA_FILE, "w") as f:
        json.dump({}, f)

def get_video_metadata():
    with open(METADATA_FILE, "r") as f:
        return json.load(f)

def save_video_metadata(metadata):
    with open(METADATA_FILE, "w") as f:
        json.dump(metadata, f, indent=4)


def get_user(username: str):
    return USERS.get(username)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(request: Request):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = request.cookies.get("access_token")
    if not token:
        # Fallback to Authorization header if no cookie token (e.g., for API clients)
        try:
            token = await oauth2_scheme(request)
        except HTTPException:
            raise credentials_exception

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        user = get_user(username)
        if user is None:
            raise credentials_exception
        return user
    except JWTError:
        raise credentials_exception

async def transcode_video(input_path: str, output_path: str):
    # This version will transcode to WebM (VP9) with more aggressive settings
    # to ensure a noticeable change in file size/type and higher CPU utilization.
    command = [
        "ffmpeg",
        "-i", input_path,
        "-c:v", "libvpx-vp9", # VP9 video codec
        "-crf", "30",         # Constant Rate Factor for quality (higher = lower quality, smaller file, more CPU)
        "-b:v", "0",          # VBR, quality-based VBR
        "-preset", "slower", # Slower preset for better compression, much higher CPU usage
        "-vf", "scale=854:-1", # Scale to 480p width, keeping aspect ratio (lower resolution for smaller file)
        "-c:a", "libopus",    # Opus audio codec for WebM
        "-b:a", "96k",        # Audio bitrate
        output_path
    ]
    process = await asyncio.create_subprocess_shell(
        " ".join(command),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await process.communicate()
    if process.returncode != 0:
        raise Exception(f"FFmpeg transcoding failed: {stderr.decode()}")

@app.post("/transcode/{video_id}")
async def transcode_video_endpoint(request: Request, video_id: str, current_user: dict = Depends(get_current_user)):
    metadata = get_video_metadata()
    video = metadata.get(video_id)

    if not video or video["owner"] != current_user["username"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found or not authorized")

    if video["status"] == "transcoding":
        return templates.TemplateResponse("videos.html", {"request": request, "username": current_user["username"], "videos": [v for v in metadata.values() if v['owner'] == current_user['username']], "error": "Transcoding already in progress."})

    if video["transcoded_id"]:
        return templates.TemplateResponse("videos.html", {"request": request, "username": current_user["username"], "videos": [v for v in metadata.values() if v['owner'] == current_user['username']], "error": "Video already transcoded."})

    # Set status to transcoding before starting the process
    video["status"] = "transcoding"
    save_video_metadata(metadata)

    # Run transcoding in the background so the HTTP request can return immediately
    async def background_transcode_task():
        try:
            original_path = video["original_path"]
            # Transcoding to .webm, so change the extension
            transcoded_id = str(uuid.uuid4())
            original_filename_without_ext = os.path.splitext(video["filename"])[0]
            transcoded_filename_on_disk = f"{transcoded_id}.webm"
            transcoded_path = os.path.join(VIDEO_DIR, transcoded_filename_on_disk)

            await transcode_video(original_path, transcoded_path)

            # Update metadata after successful transcoding
            metadata = get_video_metadata() # Reload metadata to ensure it's fresh
            metadata[transcoded_id] = {
                "id": transcoded_id,
                "filename": f"{original_filename_without_ext}_transcoded.webm", # Display name
                "owner": current_user["username"],
                "uploaded_at": datetime.now().isoformat(),
                "status": "completed", # Status for transcoded file
                "original_path": transcoded_path,
                "transcoded_id": None,
                "transcoded_path": None,
            }
            metadata[video_id]["transcoded_id"] = transcoded_id
            metadata[video_id]["transcoded_path"] = transcoded_path
            metadata[video_id]["status"] = "completed" # Status for original file after transcoding
            save_video_metadata(metadata)
        except Exception as e:
            print(f"Background transcoding failed for video {video_id}: {e}")
            # Update status to error if something goes wrong
            metadata = get_video_metadata()
            if video_id in metadata:
                metadata[video_id]["status"] = "failed"
                save_video_metadata(metadata)

    asyncio.create_task(background_transcode_task())

    return templates.TemplateResponse("videos.html", {"request": request, "username": current_user["username"], "videos": [v for v in get_video_metadata().values() if v['owner'] == current_user['username']], "msg": "Transcoding started in the background. Refresh to see status updates."})


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, msg: Optional[str] = None):
    return templates.TemplateResponse("login.html", {"request": request, "msg": msg})

@app.post("/token")
async def login_for_access_token(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)
    if not user or user["password"] != form_data.password: # Simplified password check
        return templates.TemplateResponse("login.html", {"request": request, "msg": "Incorrect username or password"})
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"], "roles": user["roles"]},
        expires_delta=access_token_expires
    )
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=access_token, httponly=True, expires=access_token_expires.total_seconds())
    return response

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request, current_user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("index.html", {"request": request, "username": current_user["username"]})

@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request, current_user: dict = Depends(get_current_user), msg: Optional[str] = None, error: Optional[str] = None):
    return templates.TemplateResponse("upload.html", {"request": request, "username": current_user["username"], "msg": msg, "error": error})

@app.post("/uploadfile/")
async def create_upload_file(request: Request, file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    try:
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        file_on_disk_name = f"{file_id}{file_extension}"
        file_location = os.path.join(VIDEO_DIR, file_on_disk_name)

        # Save the original file
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        metadata = get_video_metadata()
        metadata[file_id] = {
            "id": file_id,
            "filename": file.filename,
            "owner": current_user["username"],
            "uploaded_at": datetime.now().isoformat(),
            "status": "uploaded", # Initial status
            "original_path": file_location,
            "transcoded_id": None,
            "transcoded_path": None,
        }
        save_video_metadata(metadata)

        return templates.TemplateResponse("upload.html", {"request": request, "username": current_user["username"], "msg": f"File '{file.filename}' uploaded successfully!"})
    except Exception as e:
        return templates.TemplateResponse("upload.html", {"request": request, "username": current_user["username"], "error": f"Error uploading file: {e}"})

@app.get("/videos", response_class=HTMLResponse)
async def list_videos(request: Request, current_user: dict = Depends(get_current_user), msg: Optional[str] = None, error: Optional[str] = None):
    metadata = get_video_metadata()
    user_videos = [v for v in metadata.values() if v["owner"] == current_user["username"]]
    has_transcoding_in_progress = any(v["status"] == "transcoding" for v in user_videos)
    return templates.TemplateResponse("videos.html", {"request": request, "username": current_user["username"], "videos": user_videos, "msg": msg, "error": error, "has_transcoding_in_progress": has_transcoding_in_progress})

@app.get("/download/{video_id}")
async def download_video(video_id: str, request: Request, current_user: dict = Depends(get_current_user), transcoded: Optional[bool] = False):
    metadata = get_video_metadata()
    video = metadata.get(video_id)

    if not video or video["owner"] != current_user["username"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found or not authorized")

    file_path = None
    filename_to_serve = None

    if transcoded:
        # If 'transcoded' is true, video_id refers to the transcoded file's ID.
        # The path to the actual file is in its 'original_path' field.
        if video["status"] == "completed" and video["original_path"]:
            file_path = video["original_path"]
            # The filename for download should indicate it's transcoded, but use original for display clarity.
            filename_to_serve = f"transcoded_{video['filename']}"
    else:
        # If 'transcoded' is false, video_id refers to the original file's ID.
        if video["original_path"]:
            file_path = video["original_path"]
            filename_to_serve = video["filename"]
    
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    return FileResponse(path=file_path, filename=filename_to_serve, media_type="application/octet-stream")

@app.get("/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    return response