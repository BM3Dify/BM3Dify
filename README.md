# BM3Dify Website Starter

A browser-based Streamlit starter for BM3Dify's 3D printing business manager.

## Local setup

1. Install Python 3.10 or newer.
2. Run `pip install -r requirements.txt`.
3. Create `.streamlit/secrets.toml`:

```toml
SUPABASE_URL = "https://YOUR_PROJECT_REF.supabase.co"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
```

4. Run `streamlit run app.py`.

## Important before production

- Use Supabase Auth invitations; do not enable public sign-ups.
- Set the first admin role in Supabase after creating the admin Auth user.
- Apply the secure RLS SQL migration supplied separately in `SECURITY_AND_SETUP.sql`.
- The initial app is a starter, not a finished production system. Add admin/partner-specific UI controls, audit logs, backup procedures, and test RLS before entering real business data.
- Never commit `.streamlit/secrets.toml` or expose a Supabase service-role key.
