# Secure Cloud File Transfer

> A high-performance file-sharing application featuring a FastAPI backend, a custom Python CLI client, and direct-to-S3 streaming via pre-signed URLs.

## Features

- **Direct-to-S3 Streaming:** Files are streamed directly between the client and AWS S3. The backend never touches the file binary, saving massive amounts of server bandwidth and CPU.
- **Secure Auth & CORS:** JWT-based authentication (`python-jose`) with strict CORS policies to prevent unauthorized cross-origin requests.
- **Transfer Tracking:** PostgreSQL database tracks transfer states (`INITIATED`, `UPLOADED`, `VIEWED`) and maps them to unique public IDs.
- **Containerized:** Fully dockerized backend and database for instant local deployment.

## Architecture Flow

This project uses the **Pre-Signed URL Pattern** to decouple authentication from file storage.

```mermaid
sequenceDiagram
    participant Client as CLI 
    participant API as FastAPI Backend
    participant DB as PostgreSQL
    participant S3 as AWS S3 Bucket

    Client->>API: 1. POST /make-transfer (JWT, Metadata)
    API->>DB: 2. Create Transfer Record (Status: INITIATED)
    API->>S3: 3. Request Pre-Signed PUT URL (boto3)
    S3-->>API: 4. Return Signed URL
    API-->>Client: 5. Return Signed URL & Transfer ID
    Client->>S3: 6. PUT File (Direct Binary Stream)
    S3-->>Client: 7. Upload Success (HTTP 200)
    Client->>API: 8. PATCH /transfercomplete
    API->>DB: 9. Update Status to 'UPLOADED'
```

## Local Development Environment Setup

This project uses Docker Compose to spin up the FastAPI backend and a local PostgreSQL database. 

### Prerequisites
- [Docker & Docker Compose](https://docs.docker.com/get-docker/)
- Python 3.11+ (If you want to run the CLI client locally)
- An AWS Account with an S3 bucket created

### Step 1: Clone and Configure Environment Variables
Create a `.env` file inside the `app/` directory. You will need your AWS credentials so `boto3` can generate the signed URLs.

```bash
cd app
touch .env
```

Add the following to `app/.env`:
```env
# AWS S3 Configuration
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-actual-bucket-name

# Security
JWT_SECRET_KEY=super-secret-jwt-key-change-in-production
```

### Step 2: Update Docker Compose
To ensure Docker reads your `.env` file, open `app/docker-compose.yml` and add `env_file: .env` to the `backend` service:

```yaml
  backend:
    build: .
    container_name: local_file_backend
    restart: always
    env_file: .env  # <--- ADD THIS LINE
    ports:
      - "8000:8000"
    # ... rest of the config
```

### Step 3: Start the Backend & Database
From the `app/` directory, run:
```bash
docker-compose up --build -d
```
*This will start PostgreSQL on port `5432` and the FastAPI backend on port `8000`. The database tables will be automatically created on startup.*

### Step 4: Run the CLI Client
Open a new terminal window, navigate to the `cli_client` folder, and run the interactive terminal app:
```bash
cd ../cli_client
python main.py
```

**Note**: The current project relies on a cli client to work as a frontend. If you intend do work with a web browser frontend, you will have to change the CORS rules in app/main.py 
```python
allow_origins=["http://localhost:5500", "http://localhost:3000"] 
#or any other ports u wish to work with
```


---

## API Endpoints Overview

The backend exposes the following core endpoints (Authentication required via `Authorization: Bearer <token>`):

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/make-transfer` | Initiates a transfer. Accepts recipient username, filename, and size. Returns the S3 Pre-Signed Upload URL. |
| `PATCH` | `/transfercomplete` | Called by the client *after* a successful S3 upload to mark the database record as `UPLOADED`. |
| `GET` | `/download-transfer/{public_id}` | Verifies user access and returns a Pre-Signed Download URL for the recipient. |

## Production Deployment

For production, the backend is designed to be deployed on an AWS EC2 instance. 
Use the provided `ec2-docker-cmd.sh` script to deploy the containerized app using host networking:

```bash
chmod +x ec2-docker-cmd.sh
./ec2-docker-cmd.sh
```

## Security & Design Notes

- **CORS Protection:** The `allow_origins` array in `main.py` is strictly controlled to prevent unauthorized web clients from accessing the API.
- **Least Privilege S3:** Ensure the IAM user/role associated with your `AWS_ACCESS_KEY_ID` only has `s3:PutObject` and `s3:GetObject` permissions for your specific bucket.
- **Signed URL Expiry:** Pre-signed URLs are temporary. If a client takes too long to upload, the URL will expire, requiring them to request a new one via `/make-transfer`.

## Contributing

1. Fork the repository.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.
```

