# Deploy on Dokploy

The site is plain files served by nginx. The generated data is in the repo, so the build needs no CAD, no secrets and no environment variables.

1. Push the repo, `website/site/data` and `website/site/models` included.
2. In Dokploy, create an **Application** and set:

| Setting | Value |
|---|---|
| Provider | GitHub, `ptitty12/erect_or_set` |
| Branch | the branch you pushed, for example `main` |
| Build path | `/` |
| Build type | Dockerfile |
| Dockerfile path | `website/Dockerfile` |
| Docker context path | `website` |
| Docker build stage | leave empty |
| Environment | none |

3. Under **Domains**, add your host name with path `/`, **container port `8080`**, HTTPS on, certificate Let's Encrypt. Point the name's DNS record at the server first.
4. Deploy, then open `https://YOUR-DOMAIN/healthz`. It answers `ok`.

The image has its own health check on `/healthz`. No volumes or published ports are needed.

If the build says it cannot find `site/`, the context path is wrong. It must be the `website` folder.

## Try it here first

```
docker build -t erect-or-set website
docker run --rm -p 8080:8080 erect-or-set
```

Without Docker: `python -m http.server 8080 --directory website/site`, then open http://localhost:8080.

## Licence

The code is AGPL v3. Anyone who uses the site must be able to get the source of the version that is running, so keep the source link in the footer and push what you deploy.
