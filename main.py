"""
TechMate — AI-powered tech services & IT-support app.
"""

import os
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, constr

app = FastAPI(title="TechMate", description="AI-powered tech services & IT support")


# ---------------------------------------------------------------------------
# Keyword classifier (deterministic fallback when no LLM key is available)
# ---------------------------------------------------------------------------

_SERVICE_CATEGORIES = {
    "slow computer": {
        "category": "Performance Tuning",
        "tier": "Basic",
        "steps": [
            "Open Task Manager (Ctrl+Shift+Esc) and identify processes using high CPU or memory.",
            "Disable unnecessary startup programs via the Startup tab.",
            "Run Disk Cleanup and defragment your HDD (skip if SSD).",
            "Consider upgrading RAM or switching to an SSD if the machine is older than 4 years.",
        ],
    },
    "printer": {
        "category": "Hardware Troubleshooting",
        "tier": "Basic",
        "steps": [
            "Verify the printer is powered on and connected (USB or Wi-Fi).",
            "Restart the Print Spooler service: run `services.msc`, find 'Print Spooler', restart it.",
            "Remove and re-add the printer in Settings > Devices > Printers & scanners.",
            "Download the latest driver from the manufacturer's website.",
        ],
    },
    "virus": {
        "category": "Security & Malware Removal",
        "tier": "Standard",
        "steps": [
            "Disconnect from the internet to prevent the malware from spreading.",
            "Boot into Safe Mode and run a full scan with Windows Defender or your antivirus.",
            "Use Malwarebytes (free) for a second-opinion scan.",
            "Change all passwords from a clean device after removal.",
            "Enable real-time protection and schedule regular scans.",
        ],
    },
    "security": {
        "category": "Security & Malware Removal",
        "tier": "Standard",
        "steps": [
            "Update your operating system and all software to the latest patches.",
            "Enable two-factor authentication on all important accounts.",
            "Review installed programs and remove anything you don't recognize.",
            "Consider a security audit with our Premium consultation tier.",
        ],
    },
    "network": {
        "category": "Network & Connectivity",
        "tier": "Basic",
        "steps": [
            "Restart your router/modem: unplug for 30 seconds, then plug back in.",
            "Forget and reconnect to the Wi-Fi network.",
            "Run the Windows Network Troubleshooter (Settings > Network & Internet > Status).",
            "Flush DNS: open Command Prompt as admin and run `ipconfig /flushdns`.",
        ],
    },
    "wifi": {
        "category": "Network & Connectivity",
        "tier": "Basic",
        "steps": [
            "Check that Wi-Fi is enabled on your device (hardware switch or Fn key).",
            "Move closer to the router to rule out range issues.",
            "Change the Wi-Fi channel on your router to avoid interference (use a Wi-Fi analyzer app).",
            "Update your network adapter driver from Device Manager.",
        ],
    },
    "install": {
        "category": "Software Setup & Installation",
        "tier": "Basic",
        "steps": [
            "Verify system requirements (OS version, disk space, RAM) before installing.",
            "Download software only from the official vendor website.",
            "Run the installer as Administrator (right-click > Run as administrator).",
            "If installation fails, check the Event Viewer > Windows Logs > Application for errors.",
        ],
    },
    "software": {
        "category": "Software Setup & Installation",
        "tier": "Basic",
        "steps": [
            "Ensure your operating system meets the software's minimum requirements.",
            "Download from the official source and verify the digital signature.",
            "Run the installer with administrator privileges.",
            "If issues persist, check for compatibility mode (right-click > Properties > Compatibility).",
        ],
    },
    "lockout": {
        "category": "Account Lockout Recovery",
        "tier": "Standard",
        "steps": [
            "Wait 15 minutes and try again — many accounts lock after multiple failed attempts.",
            "Use the 'Forgot Password' link on the login page.",
            "For Windows local accounts, use a password reset disk if you created one.",
            "For domain/work accounts, contact your IT administrator.",
            "We offer emergency account recovery in our Premium tier.",
        ],
    },
    "account": {
        "category": "Account Lockout Recovery",
        "tier": "Standard",
        "steps": [
            "Try the password reset flow for the service you're locked out of.",
            "Check your email for any security alerts or lockout notifications.",
            "Verify your recovery email and phone number are up to date.",
            "Contact our support team for assisted account recovery.",
        ],
    },
}

_DEFAULT_RESPONSE = {
    "category": "General IT Support Consultation",
    "tier": "Consultation",
    "steps": [
        "Describe your issue in more detail so we can route you to the right specialist.",
        "Our team covers software setup, hardware troubleshooting, network issues, and security.",
        "You can book a 30-minute consultation to discuss your needs with a technician.",
    ],
}


def classify_issue(issue: str) -> dict:
    """Deterministic keyword-based issue classifier.

    Multi-word keywords (e.g. "slow computer") match only when *all* words
    appear in the issue.  Single-word keywords match as substrings.
    """
    lower = issue.lower()
    for keyword, response in _SERVICE_CATEGORIES.items():
        words = keyword.split()
        if len(words) > 1 and all(w in lower for w in words):
            return response
        elif len(words) == 1 and keyword in lower:
            return response
    return _DEFAULT_RESPONSE


# ---------------------------------------------------------------------------
# LLM-powered responder (used only when OPENAI_API_KEY is set)
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """You are TechMate, an AI-powered tech support assistant.
The user will describe a tech issue. Respond with:
1. A brief diagnosis.
2. Step-by-step troubleshooting instructions.
3. If the issue is beyond self-service, recommend the appropriate service tier:
   - Basic: free self-service guidance
   - Standard: remote technician session ($49)
   - Premium: on-site visit or deep security audit ($149)
Keep responses concise and actionable."""


def llm_respond(issue: str) -> str | None:
    """Try to get an LLM response; returns None on any failure."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": issue},
            ],
            temperature=0.3,
            max_tokens=512,
        )
        return completion.choices[0].message.content
    except Exception:
        return None


# ---------------------------------------------------------------------------
# API models
# ---------------------------------------------------------------------------


class HelpRequest(BaseModel):
    issue: constr(strip_whitespace=True, min_length=3, max_length=2000)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

_INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TechMate — AI-Powered Tech Support</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: #0f172a; color: #e2e8f0; min-height: 100vh;
      display: flex; flex-direction: column; align-items: center; padding: 2rem 1rem;
    }
    h1 { font-size: 2.25rem; margin-bottom: 0.25rem; color: #38bdf8; }
    .subtitle { color: #94a3b8; margin-bottom: 2rem; font-size: 1.1rem; }
    .services {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 1rem; width: 100%; max-width: 900px; margin-bottom: 2.5rem;
    }
    .card {
      background: #1e293b; border-radius: 12px; padding: 1.25rem;
      border: 1px solid #334155; transition: border-color 0.2s;
    }
    .card:hover { border-color: #38bdf8; }
    .card h3 { color: #38bdf8; margin-bottom: 0.5rem; font-size: 1.1rem; }
    .card p { color: #94a3b8; font-size: 0.9rem; line-height: 1.5; }
    .chat-box {
      width: 100%; max-width: 600px; background: #1e293b;
      border-radius: 12px; padding: 1.5rem; border: 1px solid #334155;
    }
    .chat-box h2 { color: #38bdf8; margin-bottom: 1rem; font-size: 1.3rem; }
    textarea {
      width: 100%; height: 100px; background: #0f172a; color: #e2e8f0;
      border: 1px solid #475569; border-radius: 8px; padding: 0.75rem;
      font-size: 0.95rem; resize: vertical; font-family: inherit;
    }
    textarea:focus { outline: none; border-color: #38bdf8; }
    button {
      margin-top: 0.75rem; width: 100%; padding: 0.75rem;
      background: #0ea5e9; color: #fff; border: none; border-radius: 8px;
      font-size: 1rem; font-weight: 600; cursor: pointer; transition: background 0.2s;
    }
    button:hover { background: #0284c7; }
    #result {
      margin-top: 1rem; padding: 1rem; background: #0f172a;
      border-radius: 8px; border: 1px solid #334155; white-space: pre-wrap;
      font-size: 0.9rem; line-height: 1.6; display: none;
    }
  </style>
</head>
<body>
  <h1>TechMate</h1>
  <p class="subtitle">AI-Powered Tech Support &amp; IT Services</p>

  <div class="services">
    <div class="card">
      <h3>Software Setup &amp; Installation</h3>
      <p>OS installs, application configuration, driver updates, and migration assistance.</p>
    </div>
    <div class="card">
      <h3>Performance Tuning</h3>
      <p>Slow computer diagnostics, startup optimization, RAM/SSD upgrades.</p>
    </div>
    <div class="card">
      <h3>Network &amp; Connectivity</h3>
      <p>Wi-Fi troubleshooting, router setup, VPN configuration, DNS issues.</p>
    </div>
    <div class="card">
      <h3>Security &amp; Malware Removal</h3>
      <p>Virus scans, malware removal, firewall hardening, security audits.</p>
    </div>
    <div class="card">
      <h3>Hardware Troubleshooting</h3>
      <p>Printer setup, peripheral diagnostics, hardware replacement guidance.</p>
    </div>
    <div class="card">
      <h3>Account Recovery</h3>
      <p>Password resets, lockout assistance, multi-factor authentication setup.</p>
    </div>
  </div>

  <div class="chat-box">
    <h2>Describe Your Issue</h2>
    <textarea id="issue" placeholder="e.g. My laptop is running very slow and takes forever to boot..."></textarea>
    <button onclick="submitIssue()">Get Help</button>
    <div id="result"></div>
  </div>

  <script>
    async function submitIssue() {
      const issue = document.getElementById('issue').value.trim();
      if (!issue) return;
      const resultEl = document.getElementById('result');
      resultEl.style.display = 'block';
      resultEl.textContent = 'Analyzing your issue...';
      try {
        const res = await fetch('/help', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ issue }),
        });
        const data = await res.json();
        let text = '';
        if (data.llm_response) {
          text = data.llm_response;
        } else {
          text = 'Category: ' + data.category + '\\nService Tier: ' + data.tier + '\\n\\nTroubleshooting Steps:\\n';
          data.steps.forEach((s, i) => { text += (i + 1) + '. ' + s + '\\n'; });
        }
        resultEl.textContent = text;
      } catch (e) {
        resultEl.textContent = 'Error: could not reach the server.';
      }
    }
  </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return _INDEX_HTML


@app.post("/help")
async def help_endpoint(req: HelpRequest):
    # Try the LLM first
    llm_response = llm_respond(req.issue)
    if llm_response:
        return JSONResponse({"llm_response": llm_response, "source": "openai"})

    # Fall back to keyword classifier
    result = classify_issue(req.issue)
    return JSONResponse(result)
