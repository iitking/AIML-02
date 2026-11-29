# REST API Reference Manual

> **FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.**  
> Base URL: `http://localhost/api/v1` (or `http://localhost:8000/api/v1` when accessed directly without Nginx).  
> Interactive OpenAPI documentation (Swagger UI) is available at `/api/v1/docs` and Redoc at `/api/v1/redoc`.

---

## Table of Contents
1. [Overview & Authentication](#1-overview--authentication)
2. [Error Handling & Status Codes](#2-error-handling--status-codes)
3. [Authentication Endpoints](#3-authentication-endpoints)
   - [POST /auth/register](#post-authregister)
   - [POST /auth/login](#post-authlogin)
   - [GET /auth/me](#get-authme)
4. [Study Management Endpoints](#4-study-management-endpoints)
   - [POST /studies](#post-studies)
   - [GET /studies](#get-studies)
   - [GET /studies/{id}](#get-studiesid)
   - [DELETE /studies/{id}](#delete-studiesid)
5. [Inference & Model Analysis Endpoints](#5-inference--model-analysis-endpoints)
   - [POST /inference/{study_id}/run](#post-inferencestudy_idrun)
   - [GET /inference/{study_id}/result](#get-inferencestudy_idresult)
   - [GET /inference/{study_id}/heatmap](#get-inferencestudy_idheatmap)
6. [Radiologist Review Endpoints](#6-radiologist-review-endpoints)
   - [POST /reviews](#post-reviews)
   - [GET /reviews/{study_id}](#get-reviewsstudy_id)
   - [PUT /reviews/{review_id}](#put-reviewsreview_id)
7. [User Management Endpoints](#7-user-management-endpoints)
   - [GET /users](#get-users)
   - [GET /users/{id}](#get-usersid)
8. [Audit Log Endpoints](#8-audit-log-endpoints)
   - [GET /audit/logs](#get-auditlogs)

---

## 1. Overview & Authentication

All protected endpoints require an HTTP `Authorization` header containing a valid JSON Web Token (JWT):

```http
Authorization: Bearer <jwt_access_token>
```

Tokens are issued via `POST /api/v1/auth/login`. Tokens expire 30 minutes after issuance by default.

---

## 2. Error Handling & Status Codes

All errors return standard JSON responses with the following structure:

```json
{
  "detail": "Description of the error condition"
}
```

Common HTTP status codes returned by the API:
- `200 OK`: Request succeeded.
- `201 Created`: Resource successfully created.
- `202 Accepted`: Asynchronous task accepted and enqueued.
- `400 Bad Request`: Validation failure or invalid payload.
- `401 Unauthorized`: Missing, invalid, or expired JWT token.
- `403 Forbidden`: Authenticated user lacks permission (e.g., non-admin calling admin endpoint).
- `404 Not Found`: Requested resource does not exist.
- `422 Unprocessable Entity`: Schema validation error.
- `500 Internal Server Error`: Server-side processing failure.

---

## 3. Authentication Endpoints

### POST /auth/register
Register a new system user account.

- **Authentication**: None required.
- **Request Headers**: `Content-Type: application/json`

#### Request Body Schema
```json
{
  "email": "string (valid email address)",
  "password": "string (minimum 8 characters)",
  "full_name": "string",
  "role": "string (one of: 'radiologist', 'researcher', 'admin')"
}
```

#### Example Request
```bash
curl -X POST "http://localhost/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.smith@example.hospital.org",
    "password": "SecurePassword123!",
    "full_name": "Dr. Sarah Smith",
    "role": "radiologist"
  }'
```

#### Example Response (`201 Created`)
```json
{
  "id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
  "email": "dr.smith@example.hospital.org",
  "full_name": "Dr. Sarah Smith",
  "role": "radiologist",
  "is_active": true,
  "created_at": "2026-11-15T04:10:00Z"
}
```

---

### POST /auth/login
Authenticate with user credentials to obtain an OAuth2 access token.

- **Authentication**: None required.
- **Request Headers**: `Content-Type: application/x-www-form-urlencoded` or `application/json`

#### Request Body Schema (`application/x-www-form-urlencoded` standard OAuth2)
- `username`: Email address
- `password`: User password

#### Example Request
```bash
curl -X POST "http://localhost/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=dr.smith@example.hospital.org&password=SecurePassword123!"
```

#### Example Response (`200 OK`)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI3YjhjYjJhOS1kM2U3LTQ5ZjMtOGI3Yy0wZTI0ZTEyYzRiOGIiLCJyb2xlIjoicmFkaW9sb2dpc3QiLCJleHAiOjE3NjM1Mjg0MDB9.ExampleSignature",
  "token_type": "bearer",
  "expires_in": 1800
}
```

---

### GET /auth/me
Retrieve current authenticated user profile and permissions.

- **Authentication**: Required (`Bearer <token>`)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/auth/me" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
  "email": "dr.smith@example.hospital.org",
  "full_name": "Dr. Sarah Smith",
  "role": "radiologist",
  "is_active": true
}
```

---

## 4. Study Management Endpoints

### POST /studies
Upload a DICOM study file or bundle for storage in Orthanc PACS and database indexing.

- **Authentication**: Required (`Bearer <token>`)
- **Request Headers**: `Content-Type: multipart/form-data`
- **Body Form-Data**:
  - `file`: Binary DICOM file (`.dcm`)
  - `patient_id` (optional): De-identified patient identifier string
  - `modality` (optional): Imaging modality (e.g., `CR`, `DX`)

#### Example Request
```bash
curl -X POST "http://localhost/api/v1/studies" \
  -H "Authorization: Bearer <jwt_access_token>" \
  -F "file=@/path/to/chest_xray_sample.dcm" \
  -F "modality=DX"
```

#### Example Response (`201 Created`)
```json
{
  "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "patient_id": "ANON_PT_98412",
  "study_instance_uid": "1.2.840.113619.2.55.3.604688419",
  "series_instance_uid": "1.2.840.113619.2.55.3.604688420",
  "orthanc_id": "e67b93c5-927361a4-9dfcba91-3891726a",
  "modality": "DX",
  "study_date": "2026-11-15",
  "status": "uploaded",
  "file_size_bytes": 15482900,
  "created_at": "2026-11-15T04:12:30Z"
}
```

---

### GET /studies
List all indexed studies with optional pagination and filters.

- **Authentication**: Required (`Bearer <token>`)
- **Query Parameters**:
  - `skip` (int, default: 0): Records to skip for pagination
  - `limit` (int, default: 20, max: 100): Maximum records to return
  - `patient_id` (string, optional): Filter by patient identifier
  - `status` (string, optional): Filter by processing status (`uploaded`, `inferred`, `reviewed`)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/studies?limit=10&status=uploaded" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "total": 45,
  "items": [
    {
      "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
      "patient_id": "ANON_PT_98412",
      "study_instance_uid": "1.2.840.113619.2.55.3.604688419",
      "modality": "DX",
      "study_date": "2026-11-15",
      "status": "uploaded",
      "created_at": "2026-11-15T04:12:30Z"
    }
  ]
}
```

---

### GET /studies/{id}
Retrieve detailed metadata for a single study by unique UUID.

- **Authentication**: Required (`Bearer <token>`)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/studies/3fa85f64-5717-4562-b3fc-2c963f66afa6" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "patient_id": "ANON_PT_98412",
  "study_instance_uid": "1.2.840.113619.2.55.3.604688419",
  "orthanc_id": "e67b93c5-927361a4-9dfcba91-3891726a",
  "modality": "DX",
  "patient_age": 58,
  "patient_sex": "M",
  "status": "uploaded",
  "dicom_preview_url": "/pacs/instances/e67b93c5-927361a4-9dfcba91-3891726a/preview",
  "created_at": "2026-11-15T04:12:30Z"
}
```

---

### DELETE /studies/{id}
Delete a study record from the database and remove associated DICOM instances from Orthanc.

- **Authentication**: Required (`Bearer <token>`, Role: `admin`)

#### Example Request
```bash
curl -X DELETE "http://localhost/api/v1/studies/3fa85f64-5717-4562-b3fc-2c963f66afa6" \
  -H "Authorization: Bearer <jwt_admin_token>"
```

#### Example Response (`200 OK`)
```json
{
  "message": "Study 3fa85f64-5717-4562-b3fc-2c963f66afa6 successfully deleted"
}
```

---

## 5. Inference & Model Analysis Endpoints

### POST /inference/{study_id}/run
Enqueue an asynchronous Celery task to execute classification, segmentation, and Grad-CAM generation for the designated study.

- **Authentication**: Required (`Bearer <token>`)
- **Request Body** (optional parameters):
```json
{
  "model_name": "densenet121",
  "generate_cam": true,
  "target_pathology": "auto"
}
```

#### Example Request
```bash
curl -X POST "http://localhost/api/v1/inference/3fa85f64-5717-4562-b3fc-2c963f66afa6/run" \
  -H "Authorization: Bearer <jwt_access_token>" \
  -H "Content-Type: application/json" \
  -d '{"generate_cam": true}'
```

#### Example Response (`202 Accepted`)
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "status": "queued",
  "message": "Inference task queued successfully. Check /inference/{study_id}/result for completion."
}
```

---

### GET /inference/{study_id}/result
Retrieve inference predictions and classification probabilities.

- **Authentication**: Required (`Bearer <token>`)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/inference/3fa85f64-5717-4562-b3fc-2c963f66afa6/result" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "status": "completed",
  "model_version": "ChestXray-DenseNet121-Classifier v1.0",
  "top_prediction": "Cardiomegaly",
  "predictions": {
    "Atelectasis": 0.124,
    "Cardiomegaly": 0.887,
    "Consolidation": 0.051,
    "Edema": 0.093,
    "Effusion": 0.432,
    "Emphysema": 0.012,
    "Fibrosis": 0.008,
    "Hernia": 0.001,
    "Infiltration": 0.231,
    "Mass": 0.045,
    "Nodule": 0.089,
    "Pleural Thickening": 0.067,
    "Pneumonia": 0.154,
    "Pneumothorax": 0.021
  },
  "heatmap_available": true,
  "inference_latency_ms": 320.5,
  "completed_at": "2026-11-15T04:14:10Z"
}
```

---

### GET /inference/{study_id}/heatmap
Fetch the generated Grad-CAM saliency overlay as a PNG image or metadata object.

- **Authentication**: Required (`Bearer <token>`)
- **Query Parameters**:
  - `format` (string, default: `image`): `image` for binary PNG, `json` for base64 encoded payload.

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/inference/3fa85f64-5717-4562-b3fc-2c963f66afa6/heatmap?format=json" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "pathology": "Cardiomegaly",
  "colormap": "jet",
  "opacity": 0.5,
  "heatmap_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
  "generated_at": "2026-11-15T04:14:10Z"
}
```

---

## 6. Radiologist Review Endpoints

### POST /reviews
Submit a certified clinical or educational review confirming or correcting model outputs.

- **Authentication**: Required (`Bearer <token>`, Role: `radiologist` or `admin`)
- **Request Headers**: `Content-Type: application/json`

#### Request Body Schema
```json
{
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "agreed_with_ai": true,
  "confirmed_diagnoses": ["Cardiomegaly"],
  "rejected_diagnoses": [],
  "severity": "moderate",
  "clinical_notes": "Enlarged cardiac silhouette confirmed on PA projection. No acute pulmonary edema noted."
}
```

#### Example Request
```bash
curl -X POST "http://localhost/api/v1/reviews" \
  -H "Authorization: Bearer <jwt_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "agreed_with_ai": true,
    "confirmed_diagnoses": ["Cardiomegaly"],
    "severity": "moderate",
    "clinical_notes": "Enlarged cardiac silhouette confirmed."
  }'
```

#### Example Response (`201 Created`)
```json
{
  "id": "e5c78099-246e-4ad2-a3ce-690db3132cf0",
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "reviewer_id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
  "agreed_with_ai": true,
  "confirmed_diagnoses": ["Cardiomegaly"],
  "severity": "moderate",
  "clinical_notes": "Enlarged cardiac silhouette confirmed.",
  "created_at": "2026-11-15T04:16:00Z"
}
```

---

### GET /reviews/{study_id}
Retrieve all reviews submitted for a given study.

- **Authentication**: Required (`Bearer <token>`)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/reviews/3fa85f64-5717-4562-b3fc-2c963f66afa6" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "reviews": [
    {
      "id": "e5c78099-246e-4ad2-a3ce-690db3132cf0",
      "reviewer_id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
      "reviewer_name": "Dr. Sarah Smith",
      "agreed_with_ai": true,
      "confirmed_diagnoses": ["Cardiomegaly"],
      "severity": "moderate",
      "clinical_notes": "Enlarged cardiac silhouette confirmed.",
      "created_at": "2026-11-15T04:16:00Z"
    }
  ]
}
```

---

### PUT /reviews/{review_id}
Update an existing radiologist review.

- **Authentication**: Required (`Bearer <token>`, Owner of the review or `admin`)
- **Request Headers**: `Content-Type: application/json`

#### Example Request
```bash
curl -X PUT "http://localhost/api/v1/reviews/e5c78099-246e-4ad2-a3ce-690db3132cf0" \
  -H "Authorization: Bearer <jwt_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "clinical_notes": "Enlarged cardiac silhouette confirmed. Cardiothoracic ratio > 0.55."
  }'
```

#### Example Response (`200 OK`)
```json
{
  "id": "e5c78099-246e-4ad2-a3ce-690db3132cf0",
  "study_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "agreed_with_ai": true,
  "clinical_notes": "Enlarged cardiac silhouette confirmed. Cardiothoracic ratio > 0.55.",
  "updated_at": "2026-11-15T04:18:22Z"
}
```

---

## 7. User Management Endpoints

### GET /users
List registered system users with pagination.

- **Authentication**: Required (`Bearer <token>`, Role: `admin`)
- **Query Parameters**: `skip` (default 0), `limit` (default 50)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/users" \
  -H "Authorization: Bearer <jwt_admin_token>"
```

#### Example Response (`200 OK`)
```json
{
  "total": 3,
  "items": [
    {
      "id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
      "email": "dr.smith@example.hospital.org",
      "full_name": "Dr. Sarah Smith",
      "role": "radiologist",
      "is_active": true,
      "created_at": "2026-11-15T04:10:00Z"
    }
  ]
}
```

---

### GET /users/{id}
Retrieve profile information for a specific user ID.

- **Authentication**: Required (`Bearer <token>`, Role: `admin` or self)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/users/7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b" \
  -H "Authorization: Bearer <jwt_access_token>"
```

#### Example Response (`200 OK`)
```json
{
  "id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
  "email": "dr.smith@example.hospital.org",
  "full_name": "Dr. Sarah Smith",
  "role": "radiologist",
  "is_active": true,
  "created_at": "2026-11-15T04:10:00Z"
}
```

---

## 8. Audit Log Endpoints

### GET /audit/logs
Query immutable audit logs for regulatory compliance and access tracing.

- **Authentication**: Required (`Bearer <token>`, Role: `admin`)
- **Query Parameters**:
  - `resource_type` (optional): `study`, `review`, `user`, `inference`
  - `action` (optional): `create`, `update`, `delete`, `inference_run`
  - `limit` (int, default: 50)

#### Example Request
```bash
curl -X GET "http://localhost/api/v1/audit/logs?resource_type=study&limit=5" \
  -H "Authorization: Bearer <jwt_admin_token>"
```

#### Example Response (`200 OK`)
```json
{
  "total": 12,
  "items": [
    {
      "id": "18f9e0ab-9706-4447-b89e-ec86b51c14a2",
      "user_id": "7b8cb2a9-d3e7-49f3-8b7c-0e24e12c4b8b",
      "action": "create",
      "resource_type": "study",
      "resource_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
      "ip_address": "172.20.0.1",
      "timestamp": "2026-11-15T04:12:30Z"
    }
  ]
}
```
