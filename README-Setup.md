# Video Processing Application

This is a REST API application built with FastAPI, designed to demonstrate core cloud computing concepts as outlined in the provided assignment document. It allows users to upload video files, transcode them using a CPU-intensive process, and manage their videos. The application is containerized with Docker and includes a basic web client for interaction.

## Features

*   **User Authentication:** Basic user login and session management using JWT (JSON Web Tokens).
*   **Video Upload:** Users can upload video files.
*   **CPU-Intensive Video Transcoding:** A process to transcode uploaded videos to WebM (VP9 codec) format, designed to significantly utilize CPU resources.
*   **Video Management:** List and download original and transcoded videos.
*   **Dockerized:** The application is packaged into a Docker container for easy deployment.
*   **Web Client:** A simple HTML/Tailwind CSS interface to interact with the API endpoints.

## Assignment Requirements Implemented

This application addresses several core and additional criteria from the assessment:

### Core Criteria

*   **CPU Intensive Task:** The video transcoding process (converting to WebM using `libvpx-vp9` with `crf 30` and `preset slower`) is designed to be CPU-intensive, capable of exceeding 80% CPU usage for an extended time.
*   **Data Types:**
    *   **Unstructured Data:** Video files (original and transcoded) stored in `data/videos`.
    *   **Structured Data (without ACID requirements):** Video metadata (filename, owner, status, paths, etc.) stored in `data/metadata.json`. User login data is handled separately.
*   **Containerise the App:** The application is bundled into a Docker container via the `Dockerfile`.
*   **REST API:** The application provides a REST-based API as its primary interface with clearly defined endpoints for various functionalities.
*   **User Login:** Basic user login and session management with JWT are implemented using hardcoded credentials.

### Additional Criteria

*   **Web client:** The application includes a client, accessible with a web browser, that interfaces with all primary API endpoints.

## Setup and Running the Application (with Docker)

### Prerequisites

*   Docker Desktop (or Docker Engine) installed and running.

### 1. Build the Docker Image

Navigate to the root directory of this project in your terminal where `Dockerfile` and `main.py` are located.

```bash
docker build -t video-processing-app .
```

### 2. Run the Docker Container

Once the image is built, run the container. This will map port 8000 of your host machine to port 8000 inside the Docker container.

```bash
docker run -d --name video-app -p 8000:8000 video-processing-app
```

### 3. Verify Application Status

Wait for about 20-30 seconds for the application to start up. You can check the container logs to confirm it's running:

```bash
docker logs video-app
```

You should see output similar to `Uvicorn running on http://0.0.0.0:8000`.

### 4. Access the Application

Open your web browser and go to:

```
http://localhost:8000
```

## API Endpoints and How to Test Them

The application provides a web client, but you can also interact with the API directly using tools like Postman, Insomnia, `curl`, or Python's `requests` library.

### Authentication

The application uses JWT for session management. Upon successful login, an `access_token` cookie is set, which is then used for authenticating subsequent requests.

*   **Hardcoded Users:**
    *   Username: `user1`, Password: `password1`
    *   Username: `admin`, Password: `adminpassword`

#### `GET /login`

*   **Description:** Displays the login page.
*   **Method:** GET
*   **Example (Browser):** Navigate to `http://localhost:8000/login`

#### `POST /token`

*   **Description:** Authenticates a user and issues a JWT access token.
*   **Method:** POST
*   **Parameters:**
    *   `username` (form data): User's username.
    *   `password` (form data): User's password.
*   **How to test:**
    *   **Web Client:** Use the login form at `http://localhost:8000/login`.
    *   **`curl` example:**
        ```bash
        curl -X POST -d "username=user1&password=password1" http://localhost:8000/token -c cookies.txt
        ```
        (The `-c cookies.txt` will save the session cookie, which `curl` will then use for subsequent requests.)

#### `GET /logout`

*   **Description:** Clears the authentication cookie and redirects to the login page.
*   **Method:** GET
*   **How to test:**
    *   **Web Client:** Click the "Sign Out" button in the navigation bar.
    *   **`curl` example (assuming `cookies.txt` exists from login):**
        ```bash
        curl -X GET http://localhost:8000/logout -b cookies.txt
        ```

### Video Management

#### `GET /`

*   **Description:** Displays the home page, redirecting to login if not authenticated.
*   **Method:** GET
*   **How to test:** Navigate to `http://localhost:8000`.

#### `GET /upload`

*   **Description:** Displays the video upload form. Requires authentication.
*   **Method:** GET
*   **How to test:**
    *   **Web Client:** Log in and click "Upload Video" in the navigation bar.

#### `POST /uploadfile/`

*   **Description:** Uploads a video file. Requires authentication.
*   **Method:** POST
*   **Parameters:**
    *   `file` (file upload): The video file to upload (e.g., MP4, AVI, MOV).
*   **How to test:**
    *   **Web Client:** Use the upload form at `http://localhost:8000/upload`.
    *   **`curl` example (replace `path/to/your/video.mp4` with an actual file and ensure `cookies.txt` is present):**
        ```bash
        curl -X POST -b cookies.txt -F "file=@path/to/your/video.mp4" http://localhost:8000/uploadfile/
        ```

#### `GET /videos`

*   **Description:** Displays a list of videos uploaded by the authenticated user, showing their status (uploaded, transcoding, completed, failed) and options to download or transcode. Requires authentication.
*   **Method:** GET
*   **How to test:**
    *   **Web Client:** Log in and click "My Videos" in the navigation bar.

#### `POST /transcode/{video_id}`

*   **Description:** Initiates a CPU-intensive transcoding process for the specified video. The video is converted to WebM (VP9 codec), scaled to 480p, and compressed. This runs in the background. Requires authentication.
*   **Method:** POST
*   **Path Parameter:**
    *   `video_id` (string): The unique ID of the video to transcode (obtained from `/videos` endpoint).
*   **CPU Utilization:** This operation is specifically configured to be CPU-intensive. You should observe a significant spike in CPU usage on the server where the Docker container is running (e.g., using `htop` or Task Manager) for the duration of the transcoding process.
*   **Output:** The transcoded file will be a `.webm` file, typically smaller in size and different in format/resolution from the original.
*   **How to test:**
    *   **Web Client:** On the "My Videos" page, click the "Transcode Video" button next to an uploaded video.
    *   **`curl` example (replace `YOUR_VIDEO_ID` with an actual video ID from `/videos` and ensure `cookies.txt` is present):**
        ```bash
        curl -X POST -b cookies.txt http://localhost:8000/transcode/YOUR_VIDEO_ID
        ```

#### `GET /download/{video_id}`

*   **Description:** Downloads an original or transcoded video file. Requires authentication.
*   **Method:** GET
*   **Path Parameter:**
    *   `video_id` (string): The unique ID of the video (either original or transcoded) to download.
*   **Query Parameter:**
    *   `transcoded` (boolean, optional): Set to `true` to download the transcoded version. Defaults to `false` (downloads original).
*   **How to test:**
    *   **Web Client:** On the "My Videos" page, click "Download Original" or "Download Transcoded".
    *   **`curl` example (for original, replace `YOUR_VIDEO_ID`):**
        ```bash
        curl -X GET -b cookies.txt http://localhost:8000/download/YOUR_VIDEO_ID -o original_video.mp4
        ```
    *   **`curl` example (for transcoded, replace `YOUR_TRANSCODED_VIDEO_ID`):**
        ```bash
        curl -X GET -b cookies.txt "http://localhost:8000/download/YOUR_TRANSCODED_VIDEO_ID?transcoded=true" -o transcoded_video.webm
        ```

## JWT (JSON Web Token) Usage

JWTs are used for secure session management:

1.  **Login (`POST /token`):** When a user successfully logs in, the server creates a JWT containing their username and roles. This token is then returned to the client and set as an `access_token` HTTP-only cookie.
2.  **Authentication (`Depends(get_current_user)`):** For all protected endpoints, FastAPI uses a dependency injection (`get_current_user`). This function first attempts to retrieve the `access_token` from the request cookies. If found, it decodes and validates the JWT using the `SECRET_KEY`. If the token is valid, the user's information is extracted and provided to the endpoint. If the token is missing, invalid, or expired, an `HTTPException` (401 Unauthorized) is raised.
3.  **Logout (`GET /logout`):** The logout endpoint simply clears the `access_token` cookie, effectively ending the user's session.

This approach ensures that user authentication is handled securely, without storing session state on the server (stateless authentication), which is beneficial for scalability in cloud environments.

## CPU-Intensive Transcoding Details

The `transcode_video` function utilizes `ffmpeg` to perform the CPU-intensive task. Here are the key parameters and their impact:

*   **`libvpx-vp9` codec:** This is the VP9 video codec, known for its high compression efficiency but also its computational intensity, especially at higher quality settings.
*   **`-crf 30` (Constant Rate Factor):** This parameter controls the visual quality. A higher CRF value means lower quality (more compression) but generally requires more CPU cycles to achieve that compression.
*   **`-b:v 0` (Variable Bitrate):** This tells `ffmpeg` to use a quality-based variable bitrate, letting the encoder decide the bitrate based on the CRF, further contributing to CPU work.
*   **`-preset slower`:** Presets balance encoding speed with compression efficiency. `slower` or `very slow` presets instruct `ffmpeg` to spend more time analyzing the video, resulting in better compression and smaller file sizes, but at the cost of significantly higher CPU usage and longer processing times.
*   **`-vf scale=854:-1`:** This scales the video to a width of 854 pixels (480p), with the height automatically adjusted to maintain the aspect ratio. This reduces the resolution, contributing to a smaller file size and a different visual output compared to the original.
*   **`libopus` audio codec:** A high-quality, efficient audio codec for the WebM container.

These combined settings ensure that the transcoding process is genuinely CPU-bound, providing a clear demonstration for load testing as required by the assignment.
