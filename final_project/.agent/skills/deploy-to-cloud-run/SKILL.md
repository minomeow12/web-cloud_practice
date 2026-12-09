---
name: deploy-to-cloud-run
description: >-
  builds, tests, validates, and deploys the dear-diary application to google cloud run
  with secrets injected from google secret manager. use when the user asks to deploy
  the application, release to cloud run, or verify deployment readiness.
---

# deploy to cloud run

this skill guides the coding agent through validating, testing, and deploying the **dear-diary** web application to google cloud run safely and securely.

---

## required configuration

- **project id:** `cloud-nguyen-evelynng`
- **service name:** `dear-diary`
- **region:** `us-west1`
- **required environment variables & secret manager mappings:**
  - `GEMINI_API_KEY` -> `gemini-api-key:latest`
  - `SPOTIFY_CLIENT_ID` -> `spotify-client-id:latest`
  - `SPOTIFY_CLIENT_SECRET` -> `spotify-client-secret:latest`
  - `YOUTUBE_API_KEY` -> `youtube-api-key:latest`

---

## workflow steps

### step 1: validate product specifications & requirements
- read `PRODUCT_SPEC.md` at the project root.
- confirm that all frontend files (`static/index.html`, `static/style.css`, `static/app.js`) and backend files (`app/main.py`, `app/llm.py`, `app/agent.py`, `app/safety.py`, `app/tools/songs.py`, `app/tools/videos.py`) meet the specification requirements.

### step 2: run automated tests
- run all local test suites (e.g., `pytest`).
- ensure all unit and integration tests pass before proceeding to build.

### step 3: check for hardcoded secrets
- scan the codebase for hardcoded api keys or credentials (gemini, spotify, youtube, google cloud).
- verify that all credentials are read strictly from environment variables via `os.environ` or `os.getenv`.

### step 4: verify git & docker exclusions
- check `.gitignore` and `.dockerignore`.
- verify that `.env`, `.env.local`, `__pycache__`, and virtual environments are explicitly ignored in both `.gitignore` and `.dockerignore`.
- ensure only `.env.example` (with empty template values) is tracked in version control.

### step 5: build and test docker container locally
- build the docker image locally:
  ```bash
  docker build -t dear-diary:local .
  ```
- run the container locally with a test port mapping (e.g. `PORT=8080`):
  ```bash
  docker run --rm -d -p 8080:8080 -e PORT=8080 --name dear-diary-test dear-diary:local
  ```
- test the local health check endpoint:
  ```bash
  curl -f http://localhost:8080/health
  ```
- stop and remove the test container:
  ```bash
  docker stop dear-diary-test
  ```

### step 6: verify dynamic port configuration
- verify `Dockerfile` uses `CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}` or equivalent to dynamically bind to `$PORT`.
- verify `app/main.py` does not hardcode port numbers.

### step 7: verify google secret manager secrets
- verify that the required secrets exist in google secret manager for project `cloud-nguyen-evelynng`:
  ```bash
  gcloud secrets list --project cloud-nguyen-evelynng --filter="name:(gemini-api-key OR spotify-client-id OR spotify-client-secret OR youtube-api-key)"
  ```
- if any secret is missing, prompt the user for the value and create it (never commit or log secrets):
  ```bash
  echo -n "<SECRET_VALUE>" | gcloud secrets create <SECRET_NAME> --project cloud-nguyen-evelynng --data-file=-
  ```

### step 8: verify cloud run service account permissions
- determine the cloud run runtime service account in project `cloud-nguyen-evelynng`.
- verify it holds the **secret manager secret accessor** (`roles/secretmanager.secretAccessor`) role:
  ```bash
  gcloud projects add-iam-policy-binding cloud-nguyen-evelynng \
    --member="serviceAccount:<PROJECT_NUMBER>-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
  ```

### step 9: request user approval & deploy to cloud run
- **critical:** always request explicit user approval before executing cloud resource creation or deployment commands.
- once approved, deploy to cloud run injecting secrets via `--set-secrets`:
  ```bash
  gcloud run deploy dear-diary \
    --project cloud-nguyen-evelynng \
    --source . \
    --region us-west1 \
    --allow-unauthenticated \
    --set-secrets GEMINI_API_KEY=gemini-api-key:latest,SPOTIFY_CLIENT_ID=spotify-client-id:latest,SPOTIFY_CLIENT_SECRET=spotify-client-secret:latest,YOUTUBE_API_KEY=youtube-api-key:latest
  ```

### step 10: test deployed application & health endpoint
- retrieve the deployed service url from the deployment output.
- test the live health endpoint:
  ```bash
  curl -f https://<SERVICE_URL>/health
  ```
- test a sample chat interaction against `/api/chat` to verify end-to-end functionality.

### step 11: report deployment url & preserve execution trace
- report the live service url and health status to the user.
- summarize the validation and deployment trace clearly.
- ensure no api keys, tokens, or raw secret values are displayed in the output or logs.
