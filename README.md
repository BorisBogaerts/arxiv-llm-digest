# arXiv LLM Filter & Daily Digest

## Introduction
Subscribing to arXiv topic feeds often results in hundreds of papers per day, far more than can be reviewed manually.

This project demonstrates a **script-based pipeline** that uses a **local LLM** to:
- Filter arXiv papers by technical relevance
- Classify them into categories
- Generate concise technical summaries
- Send a daily email digest

## Design principles
- Not a library — this is a concrete example for one use case
- The main logic lives in app.py
- Conservative filtering: precision > recall
- Local inference only (no external APIs)

## Getting Started
### Requirements

- Ubuntu Linux (tested)
- `uv` package manager
- Gmail account (or other IMAP, untested)
- (recommended) VSCode recommended for editing

⚠️ Not cross-platform. Email credentials rely on Linux keyring integration. There are mechanisms to avoid this, but they are less secure and not well tested.

### Install dependencies
This project uses **uv** as package manager.
Follow the official uv installation instructions: 
https://github.com/astral-sh/uv

In the project root, run:
```python
uv sync
```
To run the application:
```python
uv run python app.py
```

## Configuration
### 0. Subscribe to arxiv topic feeds
Subscribe to relevant arXiv email digests:
https://arxiv.org/help/subscribe

### 1. Configure gmail client
**Enable IMAP**
Configure Gmail to allow IMAP access: https://support.google.com/a/answer/9003945?hl=en

**Store credentials in keyring**
Store both the email address and app password in the system keyring:

```bash
uv run python -c "import keyring; keyring.set_password('gmail', 'user', 'your_email@gmail.com')"
uv run python -c "import keyring; keyring.set_password('gmail', 'app_password', 'your_app_password')"
```
Credentials are encrypted and never stored in source code.

### 2. Configure other imap clients
To use a different email provider, override IMAP settings via `user_environment_vars.py`:
```python
IMAP_SERVER = "your_imap_server"
```
Store the email address and password in the system keyring as in the Gmail example above.

### 3. Avoiding keyring (not recommended)
If the system keyring cannot be used, credentials can be defined directly in `user_environment_vars.py`
:
```python
EMAIL_USER = "my_email@example.com"
EMAIL_PASSWORD = "my_password"
```

### 4. Configuration options
Default configuration lives in `environment_vars.py`.
User-specific overrides can be placed in `user_environment_vars.py`, which is not tracked by git.

Common options include:
- `MODEL_NAME`: The LLM model to use (default: `"Qwen/Qwen3-4B"`)
- `QUERY_LAST_N_HOURS`: Time window for fetching emails
- `INTEREST_TOPICS`: Keywords for filtering papers
- `ABSTRACT_EVALUATION_PROMPT`: Prompt for abstract filtering
- `PAPER_SUMMARY_PROMPT`: Prompt for summarization

# Automation
Daily execution can be automated via systemd user timers.
`cron` is not recommended, as it cannot access the user keyring.

To set up a systemd user timer, create the following two files in `~/.config/systemd/user/`:

`arxiv.service`
```ini
[Unit]
Description=arXiv LLM Filter & Daily Digest Service

[Service]
Type=oneshot
ExecStart=/path/to/your/project/scripts/launch.sh
```
arxiv.timer
```ini
[Unit]
Description=Runs arXiv LLM Filter & Daily Digest daily

[Timer]
OnCalendar=*-*-* 07:00:00 # Daily at 7 AM
Persistent=false

[Install]
WantedBy=timers.target
``` 

Enable and start the timer:
```bash
systemctl --user daemon-reload
systemctl --user enable --now arxiv.timer
systemctl --user list-timers # Verify it's running
```

## License
MIT License — see `LICENSE` for details.