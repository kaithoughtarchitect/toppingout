---
title: On a server
lede: A small Linux machine that keeps working when your computer sleeps. Orca on your computer becomes a window onto it: close it, and the work goes on.
find: vps, cloud, linux, ubuntu, phone, mobile, remote, tailscale, ssh, hosting, always on
sign: blue | Site access | Private road. Hard hats, SSH keys, no passwords.
---

## What to rent

| | Enough for a start |
|---|---|
| System | Ubuntu 24.04 LTS |
| Size | About 4 cores, 8 GB of memory and 50 GB of disk. One job with its foreman, its builder and the tests used 2 to 3 GB of memory |
| From whom | Any provider |
| Besides | A free [Tailscale](https://tailscale.com) account, for a private line between your computer and the server |

In the lines below, `<user>` is the user you make on the server and `<ts-ip>` is the server's address in Tailscale. Every line that begins with `sudo` is yours to type. Agents never do that, by rule.

## The eight steps

<!-- steps -->

### Lock the door

Log in with an SSH key, then make a user of your own and give it the same key.

- In `/etc/ssh/sshd_config`, set `PasswordAuthentication no` and `PermitRootLogin no`.
- Switch on automatic security updates (`unattended-upgrades`).
- Install Tailscale on the server and on your computer.
- Log in once over Tailscale, with `ssh <user>@<ts-ip>`. From here on that is the only way in.
- Close the firewall to everything except SSH over Tailscale:

```sudo
sudo ufw default deny incoming
sudo ufw allow in on tailscale0 to any port 22 proto tcp
sudo ufw enable
sudo ufw status numbered
```

The last line lists what may still come in. Every line about port 22 or OpenSSH has to say `on tailscale0`. If one doesn't, **SSH is still open to the whole internet:** take that line away with `sudo ufw delete <its number>`, and list again until only the Tailscale ones are left.

> [!CAUTION]
> Test each change in a second terminal before you close the first one. If you do lock yourself out, your provider's web console is the way back in.

### Install Orca

Download Orca's `.deb` for Linux onto the server, then:

```sudo
sudo apt-get install -y xvfb ./orca-ide_<version>_amd64.deb
sudo ufw allow in on tailscale0 to any port 6768 proto tcp
sudo loginctl enable-linger <user>
```

On Linux the command is called `orca-ide`. The last line keeps your programs running after you log out.

### Pair your computer

```server
orca-ide serve --port 6768 --pairing-address <ts-ip>
```

It prints a link. **Treat it like a password.** Paste it into Orca on your computer, under Settings, Remote Orca Servers, Add Server. Then stop it on the server with Ctrl+C, and install it so it always runs:

```server
orca-ide serve service install --port 6768 --bind <ts-ip> --pairing-address <ts-ip>
```

On your computer, set Settings, Browser, Remote server workspaces to **Server (streamed)**. Then pages load on the server, and still do when your computer is off.

### Install the tools

As `<user>`, without sudo, under `~/.local`: Node 22, `gh`, then Claude Code and Codex. Put `~/.local/bin` on your `PATH` in `~/.bashrc`.

```server
npm config set prefix ~/.local
npm install -g @anthropic-ai/claude-code @openai/codex
```

```sudo
sudo apt-get install -y python3-venv python3-pip python-is-python3
```

The last one gives you the command `python`, which the checks call.

### Sign in

```server
orca-ide account add --agent claude
orca-ide account add --agent codex
gh auth login --web
gh auth setup-git
```

Each of them gives you a link to open on your computer.

Keys for paid models go in a file that only you can read (`chmod 600`). Load that file in `~/.bashrc` and in `~/.profile`, or no program sees them. If you copy one over from Windows, look at it with `cat -A`: every line has to end in `$`, not in `^M$`.

### Bring your project

```server
git clone <your repository>
orca-ide repo add --path <the folder> --kind git
```

Install what your project needs, then Topping Out, as in [step 1 of your first board](../start/first-board.md#put-topping-out-in-your-project). Say that it runs on a server when the setup asks.

**Is Pi your builder?** Now your agent can install it, in the version that Topping Out was tested with: that stands in `.claude/skills/agent-council/references/`. Then give Pi its stop signal, in your project's folder, and start Pi again. Without it nobody notices that the builder has finished.

```server
mkdir -p ~/.pi/agent/extensions
cp .claude/skills/orca-pi-connect/pi-extension/foreman-stop.ts ~/.pi/agent/extensions/
```

### Let Codex work

Codex reads in a closed box, and Ubuntu 24.04 blocks that box until you allow it.

```sudo
sudo apt-get install -y bubblewrap
```

Save this as `/etc/apparmor.d/bwrap`:

```file /etc/apparmor.d/bwrap
abi <abi/4.0>,
include <tunables/global>

profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
```

Then load it, and try it:

```sudo
sudo apparmor_parser -r /etc/apparmor.d/bwrap
bwrap --unshare-user --ro-bind / / true && echo works
```

### Start work

In Orca on your computer, open the server's workspace and start [a job](one-job-by-hand.md) or a [night shift](night-shift.md). Then close your computer.

<!-- /steps -->

> [!DONE]
> You close your computer in the middle of a job, open it an hour later, and the job has gone on.

## Good to know

| | |
|---|---|
| **The Superintendent bot** | Its tests run on Linux. The bot itself hasn't run a board there yet, so try it on a [throwaway project](../start/first-board.md#try-it-on-a-throwaway-project-first) first |
| **Something has to be installed for the whole system** | The agent stops and asks you. It never tries `sudo` |
| **How full is it?** | `free -h` and `uptime` over SSH, or your provider's page |

## From your phone

Orca's phone app can look at the server too, with the phone in the same Tailscale network. For that the server has to listen on every address, so install it this way instead:

```server
orca-ide serve service install --port 6768 --bind 0.0.0.0 --refuse-public --pairing-address <ts-ip>
orca-ide pair --mobile --address <ts-ip>
```

The firewall still lets in Tailscale only, and Orca refuses public addresses. Scan the code it shows, and treat it like a password.
