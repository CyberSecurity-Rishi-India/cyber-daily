# Cyber Daily

One public personal LinkedIn post per day, targeting 9 AM India time. GitHub Actions can run late or skip runs. The default mode only prints a draft. No Postiz or separate OpenAI subscription is required. GitHub Models and Actions have usage limits. Leave paid usage disabled for both to avoid overages. If the model is unavailable or over quota the run fails.

## First setup

1. Create a free [GitHub account](https://github.com/signup) if needed. Install [Git](https://git-scm.com/downloads) and [GitHub CLI](https://cli.github.com/). Unzip the download into a new folder. Open Terminal there (Git Bash on Windows). Run `bash setup.sh` once. Sign in to your own account when prompted. This creates a private repository named cyber-daily and pushes the files. If a repository already has that name, choose a different name in setup.sh. If workflow upload is denied, run `gh auth refresh -h github.com -s workflow` and then `git push -u origin main` if origin was created.
2. Open the printed repository URL. Select Actions → Daily LinkedIn → Run workflow → main → Run workflow. Open the run, then the post job and the python3 bot.py step to read the draft. Manual runs always preview. Ensure GitHub Models is enabled for the repository. If the default model is unavailable, set repository variable MODEL to an available GitHub Models chat model ID.
3. Open [LinkedIn Developers](https://www.linkedin.com/developers/apps). Create or use an app. LinkedIn may require an associated company Page and administrator verification even for personal posts. Request both Share on LinkedIn and Sign In with LinkedIn using OpenID Connect under Products. Wait for access. In the [OAuth token generator](https://www.linkedin.com/developers/tools/oauth), select that app, request openid, profile and w_member_social, and authorize the personal profile you want to publish from. Copy the access token privately. Record its expiry and replace it before expiry, often around 60 days. No automatic renewal is included.
4. In the private GitHub repository open Settings → Secrets and variables → Actions → Secrets → New repository secret. Name it LINKEDIN_TOKEN and paste the access token as its value. Never put tokens in chat or files. Restrict repository write access to trusted people.
5. In the same settings under Variables create a repository variable LIVE with value true to enable public posting on the next scheduled run. Set it to false to return to previews. To stop all runs, disable Daily LinkedIn under Actions. Check the first scheduled run and your LinkedIn feed. AI can make mistakes and live runs publish without review.

## Operation

The weekly cycle covers SIEM, SOAR, XDR, PIM, PAM, SOC automation and incident readiness. The model sees recent opening lines. Exact normalized repeats are blocked, similar ideas can recur. No private security data is needed.
The workflow writes history.json to main before publishing and after LinkedIn accepts. Allow Actions to push to main. A reserved entry prevents retries after an uncertain response. Check LinkedIn before changing history. A failed attempt may skip that day. For 401 errors renew the LinkedIn token, for 403 check app scopes and repository permissions. A manual preview does not test LinkedIn authorization.

Local tests use Python 3.10+ and simulated responses. Run `python3 -m unittest -v`. See [Share on LinkedIn](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin) for the member publishing API.
