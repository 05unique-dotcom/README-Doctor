class StartupError(Exception):
    """The service refuses to start: the message lists every problem."""


REQUIRED_SECRETS = ("GROQ_API_KEY", "MCP_AUTH_TOKEN", "GITHUB_TOKEN")
_TRUTHY = {"true", "1", "yes"}


def config_problems(env: dict) -> list:
    problems = []
    app_env = env.get("APP_ENV", "development")
    if app_env not in ("development", "production"):
        return ["APP_ENV: must be 'development' or 'production'"]
    if app_env != "production":
        return problems

    if str(env.get("DEBUG", "")).strip().lower() in _TRUTHY:
        problems.append("DEBUG: must be off in production")

    for name in REQUIRED_SECRETS:
        value = env.get(name)
        if value is None or not str(value).strip():
            problems.append(f"{name}: required in production")

    origins = env.get("ALLOWED_ORIGINS")
    if origins is None or not str(origins).strip():
        problems.append("ALLOWED_ORIGINS: required in production")
    elif "*" in str(origins):
        problems.append("ALLOWED_ORIGINS: must not contain '*'")

    return problems


def start(env: dict) -> dict:
    app_env = env.get("APP_ENV", "development")
    problems = config_problems(env)
    if problems and app_env != "development":
        raise StartupError("; ".join(problems))
    return {"env": app_env, "warnings": problems}


def health(checks: dict, version: str):
    results = {}
    all_ok = True
    for name, check in checks.items():
        try:
            ok = check()
        except Exception as exc:
            results[name] = f"fail: {type(exc).__name__}"
            all_ok = False
            continue
        if ok is False:
            results[name] = "fail: returned False"
            all_ok = False
        else:
            results[name] = "ok"
    body = {
        "status": "ok" if all_ok else "degraded",
        "version": version,
        "checks": results,
    }
    return (200 if all_ok else 503), body