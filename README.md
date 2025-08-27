# VideoApp - Video Transcoding Application

## About This Application

**VideoApp** is a robust video transcoding platform where users can upload videos and have them automatically transcoded into multiple formats and resolutions. Built with modern web technologies and containerized for seamless deployment.

### 🎥 Core Features
- **Video Upload**: Users can upload videos through a clean web interface
- **Automatic Transcoding**: Videos are processed and converted to multiple formats
- **Format Support**: Handles various input formats and outputs optimized versions
- **Scalable Architecture**: Containerized design for easy scaling and deployment

### Quick Setup
Want to run VideoApp locally or set it up in your environment? Check out detailed setup guide:
**[Setup Instructions → README-Setup.md](./README-Setup.md)**

---

# Docker to AWS ECR to Running Container: The Real-World Deployment Guide

Ever been handed just an IP address, PEM file, and AWS credentials with the expectation to "just push your Docker image to ECR"? Yeah, me too. This repo documents my battle with authentication errors and how I finally conquered them while deploying VideoApp.

## The Reality Check

This isn't your typical "perfect DevOps setup" tutorial. This is for when you:
- Don't have IAM roles pre-configured 
- Are working with temporary AWS credentials that expire
- Can't rely on fancy CI/CD pipelines
- Need to deploy from scratch with minimal access

## What You'll Learn

- Setting up Docker on EC2 from zero
- Handling AWS CLI with temporary session tokens  
- Conquering the dreaded "UnrecognizedClientException" 
- Building and pushing images when everything goes wrong
- Running the docker container from this Image
- Real debugging strategies for authentication nightmares

## What You Need

- AWS EC2 instance (Ubuntu)
- PEM key file 
- AWS credentials (the temporary kind that expire)
- Your Docker app with Dockerfile (VideoApp in this case)
- Patience (lots of it)

## Quick Start Commands

```bash
# 1. Get Docker running
sudo apt update -y && sudo apt install docker.io -y
sudo systemctl start docker && sudo systemctl enable docker
sudo usermod -aG docker $USER

# 2. Install AWS CLI v2
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip && sudo ./aws/install

# 3. Configure credentials (the tricky part)
aws configure
export AWS_SESSION_TOKEN="your-long-session-token"

# 4. Authenticate with ECR
aws ecr get-login-password --region ap-southeast-2 | docker login --username AWS --password-stdin YOUR_ECR_URI

# 5. Build and push VideoApp
docker build -t videoapp .
docker tag videoapp:latest YOUR_ECR_URI/videoapp:latest
docker push YOUR_ECR_URI/videoapp:latest

# 6. Run the container
docker pull YOUR_ECR_URI/videoapp:latest
docker run -d -p 8080:8080 --name videoapp-container YOUR_ECR_URI/videoapp:latest
# or use the local image name if you prefer
# docker run -d -p 8080:8080 --name <Contaienr Name> <Image Name>
```

## The Error Hall of Fame

**"The security token included in the request is invalid"**  
Translation: Your session token expired or environment variables are fighting each other.

**"Cannot perform an interactive login from a non TTY device"**  
Translation: AWS authentication isn't working (despite what the error suggests).

**"UnrecognizedClientException"**  
Translation: AWS doesn't know who you are right now.

## Emergency Debugging Commands

```bash
# Clear the chaos
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN

# Check what's actually set
env | grep AWS

# Test if AWS recognizes you
aws sts get-caller-identity

# Verify VideoApp is running
curl localhost:8080
docker logs videoapp-container
```

## 📚 Want the Full Story?

This README gives you the commands, but if you want to understand *why* these errors happen and see my complete debugging journey (including the 4-hour authentication nightmare), check out my detailed blog post:

**[Docker to AWS ECR: A Developer's Battle with Authentication Errors and How I Finally Won](https://muhammadhabib.vercel.app/blog/docker-to-aws-ecr-deployment)**

The blog covers:
- The complete step-by-step process with real error messages
- Why AWS authentication is so confusing
- Debugging strategies that actually work
- Lessons learned the hard way
- Stories that'll make you feel better about your own debugging sessions
- The full deployment cycle from ECR to running container

## 🤝 Connect & Learn More

- **LinkedIn**: [Muhammad Habib](https://www.linkedin.com/in/muhammadhabib-urrehman/) - Connect for more DevOps adventures
- **Blog**: [My Technical Blogs](https://muhammadhabib.vercel.app/blog) - Where I turn debugging nightmares into helpful guides

---