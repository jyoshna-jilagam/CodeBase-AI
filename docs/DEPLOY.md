# Deploy to Hugging Face Spaces
1. New Space -> SDK: Docker. Put `sdk: docker` and `app_port: 7860` in the Space README front-matter.
2. Push this repo. Add `OPENROUTER_API_KEY` as a Space secret.
3. Open the app, Connect Repository, index. Free Spaces have ephemeral disk, so re-index after restarts.
