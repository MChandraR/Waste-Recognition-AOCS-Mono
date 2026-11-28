# Gunakan image Python resmi dari AWS Lambda
FROM public.ecr.aws/lambda/python:3.13

# Salin file requirements
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Salin semua folder app ke direktori kerja Lambda (${LAMBDA_TASK_ROOT})
COPY ./app ${LAMBDA_TASK_ROOT}/app

# Jika kamu butuh file .env (opsional, disarankan via AWS Lambda Env Vars)
# COPY .env ${LAMBDA_TASK_ROOT}

# Set perintah utama ke handler Mangum
# Format: [nama_file].[nama_variable_handler]
CMD [ "app.main.handler" ]