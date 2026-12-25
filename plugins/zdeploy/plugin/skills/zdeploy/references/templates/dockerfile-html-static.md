# Template: HTML Static

Detect signal: `index.html` at root, no `package.json`.

## Generated `Dockerfile`

```dockerfile
FROM nginx:alpine

# Copy all static files to nginx web root
COPY . /usr/share/nginx/html/

EXPOSE 80
```

## Generated `.dockerignore` (only if user doesn't have one)

```
.git
.gitignore
.dockerignore
*.md
.DS_Store
node_modules
.vscode
.idea
.claude
```

## Port

`80` — auto-detected by `zdeploy detectAppPort` from base image `nginx`. No need to override.

## Deploy command

Always pass `--build-type dockerfile`:

```bash
zdeploy app deploy --local -a <appId> --build-type dockerfile -y
```

## SPA fallback (optional)

If user has `nginx.conf` at root → COPY it. If user wants SPA fallback (`/anything` →
`index.html`) but doesn't have `nginx.conf`, ask first then generate:

```nginx
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

…and add to Dockerfile:

```dockerfile
COPY nginx.conf /etc/nginx/conf.d/default.conf
```

## Test fixture (smoke test)

```bash
mkdir /tmp/test-html && cd /tmp/test-html
echo '<h1>Hello from skill</h1>' > index.html
# ...invoke skill...
# Expect: deploy success, URL returns 200 with "Hello from skill"
```
