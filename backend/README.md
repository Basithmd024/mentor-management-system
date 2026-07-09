# Mentor Management System Backend

This repository houses the FastAPI backend infrastructure. 

## Environment Configuration
To run this project properly, copy `.env.example` to `.env`.

```bash
cp .env.example .env
```

### Security Setting: JWT Cookies
This application uses secure, HttpOnly cookies for JWT transportation to prevent XSS attacks. The behavior of the cookie changes based on your environment:

- **Development**: Ensure `.env` has `ENV=development` (the default). The cookie will transport over standard HTTP.
- **Production**: Ensure `.env` has `ENV=production`. This activates `secure=True` on the cookies, meaning **HTTPS is strictly required** for the cookies to be accepted by the browser and transmitted back to the server. If deploying to a remote host without HTTPS, authentication will fail silently in the browser.

### Security Setting: CORS Hardening
This application enforces strict CORS policies to protect against unauthorized Cross-Origin request execution, which is intrinsically tied to supporting `allow_credentials`.
- Never use `"*"` matching with `allow_credentials=True`. It is inherently vulnerable and blocked by browsers.
- **Production**: In your deployed environment, set `FRONTEND_ORIGIN` inside `.env` directly tracking your frontend web domains (Example: `FRONTEND_ORIGIN=https://my-dashboard.site.com`).

### Security Setting: Rate Limiting
To prevent brute-force credential stuffing and DoS attacks against the authentication pool, **SlowAPI** is enforced on critical endpoints.
- `/auth/login` is hard-capped at **5 requests per minute** per IP address.
- Clients exceeding this limit will receive an HTTP `429 Too Many Requests` with the detail: *"Too many login attempts. Please try again later."*
- To increase or decrease this rate limit, modify the `@limiter.limit("5/minuhaite")` decorator residing in `backend/app/auth.py`.

### Security Setting: CSRF Protection
To prevent Cross-Site Request Forgery attacks from hijacking authenticated browser sessions, the system implements the **Double Submit Cookie** pattern.
- On successful login, the server automatically issues a standard `csrf_token` cookie alongside the JWT token.
- **Frontend Integration Required**: The frontend application **MUST** read the `csrf_token` cookie and manually include it in a dedicated header labeled `"X-CSRF-Token": <token>` for out-of-band validation.
- Every state-changing endpoint (POST, PUT, DELETE) explicitly checks that the `X-CSRF-Token` header strictly matches the `csrf_token` cookie origin before fulfilling the transaction. Missing or mismatched headers will return a standard `HTTP 403 CSRF validation failed` code.
