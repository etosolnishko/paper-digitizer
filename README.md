# Paper Digitizer

Extract data from scientific figures and numeric tables into CSV with **Codex** or **Claude Code**.

**v1.0-beta.3** · [Install](#install) · [Try the demo](#try-the-demo) · [Technical guide](GUIDE.md)

| Input · [demo.png](examples/demo.png) | Output · [coordinates.csv](examples/coordinates.csv) |
| :---: | :---: |
| <img src="examples/demo.png" width="320" alt="Bar chart with responses of 2, 5 and 8 for groups A, B and C"> | <pre>X,Response&#10;A,2&#10;B,5&#10;C,8</pre> |

The preview rounds the measured values. The [CSV](examples/coordinates.csv) keeps the original precision.

## How it works

Codex or Claude Code reads the figure or table and plans the extraction. In a local session, Python measures and checks the values on your computer, then saves them to CSV.

**Privacy.** Your AI app may send file contents to its model provider. Asking for “local extraction only” skips public DOI lookups but does not disable cloud processing by the app.

**Cost.** Paper Digitizer charges no separate fee. AI usage counts toward your [Codex](https://developers.openai.com/codex/pricing/) or [Claude Code](https://code.claude.com/docs/en/costs) plan or is billed at your API rates.

## Install

1. Select **Code → Download ZIP**, extract the archive and open the folder containing `SKILL.md`.
2. In a terminal in that folder, run the command for your app and operating system.
3. After the tests pass, start a new session in the same folder.

| App | macOS or Linux | Windows PowerShell |
| --- | --- | --- |
| Codex | `sh install.sh codex` | `.\install.ps1 codex` |
| Claude Code | `sh install.sh claude` | `.\install.ps1 claude` |

The installer downloads uv, Python 3.12 and the required packages. It needs an internet connection. Keep `~/.paper-digitizer` in place.

<details>
<summary>Updating an existing installation</summary>

Run the command from a newly extracted copy. Append `--upgrade` on macOS or Linux, or `-Upgrade` on Windows. The installer backs up a recognized installation before replacing it.

If Codex detects an older copy in `~/.codex/skills/paper-digitizer`, move that folder outside the skills directory first. The new installer uses `~/.agents/skills/paper-digitizer`.

</details>

## Try the demo

**Codex**

```text
$paper-digitizer Extract examples/demo.png into CSV. Use local extraction only.
```

**Claude Code**

```text
/paper-digitizer Extract examples/demo.png into CSV. Use local extraction only.
```

Open `coordinates.csv`. The three rows should give approximately **2, 5 and 8** for A, B and C.

## Use your own figure

Attach a PDF, PNG or JPG. Start with a single panel and include the axes, units, legend and caption.

> Extract the data points from panel B into CSV, one column per series. Keep missing values blank and flag any points that need review.

Check the output against the original before using it in research. Overlapping markers, error bars and cropped axes can affect measurements. Blank cells indicate unresolved values.

**Feedback.** Include your app, operating system, input format and expected versus actual values. Share only examples you have permission to disclose.
