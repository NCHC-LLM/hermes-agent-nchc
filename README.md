# Hermes Agent × NCHC

[繁體中文](README.zh-TW.md)

Use Hermes Agent with models from NCHC GenAI Portal.

## Quick start

For **Linux, macOS, and WSL2**. Requires Git and curl.

```bash
curl -fsSL https://raw.githubusercontent.com/princesswinnie1122/hermes-agent-nchc/main/install.sh | bash
```

Enter your NCHC API key when prompted. Your input is hidden; the installer handles the download and setup.

Open a new terminal and start chatting:

```bash
hermes
```

## API key

Get your own key from [NCHC GenAI Portal](https://portal.genai.nchc.org.tw/) or your account administrator.

Your key is saved in `~/.hermes/.env`. If you skipped the prompt, open that file and fill in `NCHC_API_KEY`. See [`.env.example`](.env.example) for the blank template. Keep real keys out of Git.

## Useful commands

| Command | Purpose |
| --- | --- |
| `hermes model` | Switch models or providers |
| `hermes status` | View your configuration |
| `hermes doctor` | Check for problems |
| `hermes setup gateway` | Set up messaging integrations |

<details>
<summary>Other installation options</summary>

Already cloned the repo? Run `bash setup-hermes.sh` from its directory.

Add `--all` for optional integrations, or `--non-interactive` to skip prompts. To use a separate profile, set `HERMES_HOME` before installing and running Hermes.

</details>

## License

Based on [Nous Research's Hermes Agent](https://github.com/NousResearch/hermes-agent). [MIT License](LICENSE).
