# Gunakan image Python resmi dari AWS Lambda
FROM public.ecr.aws/lambda/python:3.13

# Salin file requirements
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Salin semua folder app ke direktori kerja Lambda (${LAMBDA_TASK_ROOT})
COPY ./app ${LAMBDA_TASK_ROOT}/app
COPY ./app ${LAMBDA_TASK_ROOT}/dataset

# Jika kamu butuh file .env (opsional, disarankan via AWS Lambda Env Vars)
# COPY .env ${LAMBDA_TASK_ROOT}

# Set perintah utama ke handler Mangum
# Format: [nama_file].[nama_variable_handler]
CMD [ "app.main.handler" ]

# Command to push to aws
# aws ecr get-login-password --region ap-southeast-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com
# docker buildx build --platform linux/amd64 -t <account-id>.dkr.ecr.<region>.amazonaws.com/waste-rec-aocs-repository:latest --provenance=false  --push .