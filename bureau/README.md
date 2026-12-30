# The Detective bureau

Three bots in [n8n Werk](https://github.com/n8n-io/werk) on the owner's Mac. They read and report, and change nothing. The plan and its reasons are in `openspec/changes/werk-detective-bureau/`.

| Bot | Job | Runs | When |
|---|---|---|---|
| Poirot | Bookkeeper: orders, nod's trial, money and the site | `bureau/morning.py` | 07:45 each day |
| Maigret | Chief: one short message from Poirot's report | `bureau/post.py` | When Poirot reports |
| Marple | Guard: did the newest version go live? | `bureau/deploys.py`, then `bureau/post.py` | 01:30, 07:30, 13:30 and 19:30 |

**The bots do not exist yet.** First we test on the Mac whether Werk can limit them well enough. Their files and the steps to set them up follow after that. The scripts work without Werk.

## The scripts

They take no arguments, because each bot is allowed one exact command, with the full path. They need Python 3.12 or newer, `curl`, and for the numbers a `fly` login.

- **`bureau/morning.py`** prints the numbers. It compares orders with the report of the last day it ran. A source that cannot be read is named, and the rest still counts.
- **`bureau/deploys.py`** prints `SEND` or `QUIET` and one sentence. It asks GitHub first and leaves the site alone when nothing new was merged. A problem is sent once, and once more when it is solved.
- **`bureau/post.py`** sends `message.txt` from the folder it is started in, then deletes it. It refuses more than 1,500 characters or 10 lines, 8 characters that could be the start of a case's id, and links that could lead to a case. It cannot recognise a title, a place or a clue.

What they remember is in `~/.detective-bureau/`: totals, commits and times. Delete the folder to start anew.

## The copy of the repo

The bots run the scripts from a clone that nobody works in, and that is not a folder of a bot. Update it by hand with `git pull`, after a look at what is new in `bureau/`, `scripts/check_site.sh` and the skill `cost-check`. It never updates itself, because merged code would then run on the Mac with nobody looking.

## The Slack channel

1. Make a private channel and a [Slack app with an incoming webhook](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/) for it.
2. Put the address into the keychain. The command asks for it, so it does not end up in the history of the terminal:

   ```sh
   security add-generic-password -U -s detective-bureau-slack -a slack -w
   ```

3. Try it from an empty folder: `echo "The bureau is open." > message.txt`, then `python3 <clone>/bureau/post.py`.

The address is a secret: whoever has it can write to the channel. Never put it into the repo, a message or a bot.

## Stop

- **One bot:** switch off its routines in Werk. A bot without them runs only when somebody writes to it.
- **All of them:** quit Werk. Nothing runs while it is closed. A missed routine runs once when it opens again, so switch the routines off first if they shall stay quiet.
- **The address leaked, or a bot writes nonsense:** remove the webhook in the settings of the Slack app. The old address stops working at once, and the game and its deploys do not notice. `security delete-generic-password -s detective-bureau-slack` removes it from the Mac too.
