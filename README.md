
# Urban Air Quality Assistant

A bilingual, family-focused air-quality planning application
for Indian cities.

The application combines AQI readings, household preferences
and carefully validated AI-generated recommendations to help
families make practical decisions about daily exposure.

## Features

- English and Hindi interface.
- Default city: Prayagraj.
- Support for Delhi, Lucknow and Mumbai.
- WAQI live AQI lookup.
- Manual AQI fallback.
- Six Indian AQI categories.
- Gemini-powered personalized recommendations.
- Deterministic fallback recommendations.
- Persistent daily checklists.
- Severe-symptom detection in English and Hindi.
- Emergency guidance and 112 calling link.
- User registration and login.
- Argon2id password hashing.
- Separate administrator login.
- Optional mandatory TOTP authentication.
- Account lockout and idle session timeout.
- Saved plans and history.
- Privacy-conscious administrator dashboard.
- Security audit logging.
- CSRF protection.
- HTTP security headers.
- Rate limiting.
- Docker deployment support.
- Cloud Run compatibility.

## Technology

- Python 3.12
- Flask
- Flask-SQLAlchemy
- SQLAlchemy
- SQLite
- Flask-WTF
- Flask-Limiter
- Argon2
- PyOTP
- Pydantic v2
- Google GenAI SDK
- Requests
- Gunicorn
- Pytest

## Requirements

Install:

- Python 3.12
- pip
- Git
- Docker (optional)

## Installation

Clone the project:

    git clone YOUR_REPOSITORY_URL
    cd urban-air-quality-assistant

Create a virtual environment.

Windows:

    py -3.12 -m venv .venv
    .venv\Scripts\activate

Linux or macOS:

    python3.12 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

## Environment configuration

Copy the example environment file:

Windows:

    copy .env.example .env

Linux or macOS:

    cp .env.example .env

Configure:

    SECRET_KEY=your-long-random-secret
    DATABASE_URL=sqlite:///app.db
    WAQI_API_TOKEN=your-waqi-token
    GEMINI_API_KEY=your-gemini-key
    DEFAULT_CITY=Prayagraj

Administrator configuration:

    ADMIN_EMAIL=admin@example.com
    ADMIN_PASSWORD=your-strong-password
    ADMIN_TOTP_SECRET=your-base32-totp-secret
    ADMIN_TOTP_REQUIRED=true

Never commit the real .env file.

## Starting the application

Use Flask's application factory:

    flask --app "app:create_app()" run --debug

Open:

    http://127.0.0.1:5000

The application exposes:

    /healthz

A successful health check returns:

    {"status": "ok"}

## Main routes

| Route | Purpose |
|---|---|
| / | Home |
| /register | User registration |
| /login | User login |
| /logout | User logout |
| /onboarding | Household preferences |
| /dashboard | Personalized dashboard |
| /plans | Saved plans |
| /plans/ID | Plan details |
| /lang/en | English |
| /lang/hi | Hindi |
| /privacy | Privacy information |
| /account/delete | Account deletion |
| /admin/login | Administrator login |
| /admin/ | Administrator dashboard |
| /healthz | Health check |

## AQI configuration

The application queries WAQI using the configured token.

The application handles:

- HTTP failures.
- Network timeouts.
- Invalid JSON.
- Missing AQI values.
- The WAQI "-" value.
- Missing API credentials.

When live data cannot be retrieved, a manually entered AQI
reading is used when available.

Without either source, the application generates
precautionary rule-based guidance without inventing
a current AQI value.

## Gemini configuration

Set:

    GEMINI_API_KEY=your-api-key

Optionally configure:

    GEMINI_MODEL=gemini-2.5-flash

Gemini output is validated against a Pydantic schema.

Malformed output is retried once. If generation still fails,
the application uses a deterministic recommendation plan.

The application must never send email addresses, account IDs,
names or street addresses to Gemini.

Free-text household notes are treated as untrusted input.

## Administrator security

The administrator is seeded from environment configuration.

Use a strong administrator password and a dedicated
TOTP authenticator.

When ADMIN_TOTP_REQUIRED=true, password-only administrator
authentication is not permitted.

The administrator dashboard is restricted to aggregate
statistics, account status and security audit events.

It must not expose private household notes, health flags
or individual medical information.

## Running tests

Run:

    pytest

Run with coverage:

    pytest --cov=app --cov-report=term-missing

Run security tests:

    pytest -m security

Tests should use temporary SQLite databases and mocked
WAQI and Gemini calls.

No real API credentials are required for the test suite.

## Docker

Build:

    docker build -t urban-air-quality-assistant .

Run:

    docker run --rm \
      -p 8080:8080 \
      --env-file .env \
      urban-air-quality-assistant

Open:

    http://localhost:8080

The container runs as a non-root user.

Gunicorn listens on the PORT environment variable.

## Google Cloud Run deployment

Build the image:

    gcloud builds submit \
      --tag REGION-docker.pkg.dev/PROJECT/REPOSITORY/urban-air

Deploy:

    gcloud run deploy urban-air-quality-assistant \
      --image REGION-docker.pkg.dev/PROJECT/REPOSITORY/urban-air \
      --region REGION \
      --port 8080 \
      --allow-unauthenticated

Configure secrets using Google Cloud Secret Manager.

Do not place API keys or administrator passwords in
Docker image layers or source control.

### Database persistence

Cloud Run container filesystems are ephemeral.

The local SQLite database is suitable for development and
single-container testing, not durable multi-instance
production deployment.

For production, configure a persistent managed database,
such as Cloud SQL with PostgreSQL, through DATABASE_URL.

Do not assume that a SQLite file written inside a Cloud Run
container will survive instance replacement.

### Rate limiting at scale

The default in-memory rate limiter stores counters within
each application instance.

Consequently, limits are per Cloud Run instance rather
than globally shared.

For multi-instance production deployments, configure a
shared Redis-compatible rate-limit storage backend and
RATELIMIT_STORAGE_URI accordingly.

### Session and secret management

Use a strong, randomly generated SECRET_KEY.

Set secure session cookies behind HTTPS.

Configure the appropriate trusted proxy settings.

Use Secret Manager for:

- SECRET_KEY
- GEMINI_API_KEY
- WAQI_API_TOKEN
- ADMIN_PASSWORD
- ADMIN_TOTP_SECRET

Rotate secrets according to your security policy.

## Security principles

- Argon2id password hashing.
- Generic authentication errors.
- Login lockout.
- Session renewal on authentication.
- Idle session expiration.
- CSRF protection on state-changing requests.
- Strict plan ownership checks.
- Jinja autoescaping.
- Content Security Policy.
- Secure, HttpOnly and SameSite cookies.
- TOTP replay prevention.
- Opaque audit references.
- No private household health data in admin reports.
- No PII in AI prompts.
- Server-side validation.
- SQLAlchemy ORM operations.

## Medical disclaimer

Urban Air Quality Assistant provides general educational
information and is not a medical diagnostic service.

It does not replace a qualified healthcare professional.

Severe breathlessness, chest pain, fainting or blue lips
require urgent medical attention.

Call 112 or go to the nearest hospital.

## Privacy

Household notes should not contain identifying information.

The application uses limited household information to
prepare recommendations.

Users can request account deletion through the application.

## License

Choose and include an appropriate open-source license
before public distribution.
