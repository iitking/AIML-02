# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
# Orthanc DICOM server Docker image (official multi-arch for ARM64/AMD64)
FROM orthancteam/orthanc:latest

# Remove default configs to avoid duplicate key conflicts
RUN rm -rf /etc/orthanc/*

# Copy custom Orthanc configuration
COPY orthanc.json /etc/orthanc/orthanc.json
