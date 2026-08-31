FROM kivy/buildozer:latest

WORKDIR /app

# Copy project files
COPY app/ /app/app/
COPY data/ /app/data/
COPY tools/ /app/tools/
COPY requirements.txt /app/
COPY run_web.py /app/
COPY android/ /app/android/

WORKDIR /app/android

# Build APK
CMD ["buildozer", "android", "debug"]
