SELECT column_name FROM information_schema.columns WHERE table_schema='frontend' AND table_name='session';
SELECT token, "expiresAt" FROM frontend.session WHERE "expiresAt" > now() ORDER BY "expiresAt" DESC LIMIT 3;
