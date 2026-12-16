# Publishing the QRShield extension

This guide covers the Chrome Web Store and Microsoft Edge Add-ons. Both take the same
Manifest V3 package.

## Before you upload

1. **Host the API on a public HTTPS address.** The extension currently calls
   `http://127.0.0.1:8000`. Change this first in:
   - `extension/background.js` (`apiBase` default)
   - `extension/content.js` (`apiBase` default)
   - `extension/popup.js` (`DEFAULTS.apiBase` and the `#opt-api` input value)
   - `extension/popup.html` (`#opt-api` value)
   - `extension/manifest.json` (`host_permissions` → your API origin)
   - `qrshield/api/config.py` (`CORS_ORIGINS` via `QRSHIELD_CORS_ORIGINS`)
2. **Version.** Bump `version` in `extension/manifest.json` for every new upload.
3. **Host a privacy policy page** at a public URL (you can use your website or a GitHub
   Pages page). Stores require this link in the listing.

## Files to upload

Create the ZIP from the **contents** of `extension/` so `manifest.json` is at the ZIP root:

```bash
cd extension && zip -r ../qrshield-extension.zip . -x "__pycache__/*" "*.DS_Store"
```

The ZIP must contain only runtime files:

- `manifest.json`
- `background.js`
- `content.js`
- `popup.html`, `popup.js`, `buddy.js`
- `warning.html`, `warning.js`
- `icons/icon16.png`, `icon32.png`, `icon48.png`, `icon128.png`

Do not include tests, `node_modules`, `.git`, keys or source maps. The website download
route (`/downloads/qrshield-extension.zip`) already packs this folder the same way.

## Screenshots and images

Prepare these once and use them for both stores:

- **Store icon**: `icons/icon128.png` (128×128 PNG).
- **Screenshots**: at least 1, up to 5, each **1280×800** (or 640×400) PNG/JPEG. Suggested shots:
  1. A web page with a red "High risk" link label and the QRShield panel.
  2. The popup showing a red High risk result.
  3. The warning page with Buddy and the "High risk" message.
  4. The popup settings with automatic page checks on.
  5. The QR scanner result on the website.
- **Small promo tile** (optional, Chrome): 440×280 PNG, no text in the top-right corner.
- **Large promo image** (optional): 1400×560 for Edge / 1400×560 or 920×680 for Chrome.

Take real screenshots of the final build. Do not edit results.

## Permission reasons (store forms)

| Permission | Reason to paste |
| --- | --- |
| `storage` | Saves the user's settings, language, API address and a short temporary check cache on the device. |
| `contextMenus` | Adds the "Scan link with QRShield" item to the right-click menu. |
| `webNavigation` | Watches top-level page loads so it can show the warning page before a dangerous link opens, only when the user turns warnings on. |
| `scripting` | Injects the page-check script only after the user turns on automatic page checks. |
| `http://127.0.0.1:8000/*`, `http://localhost:8000/*` | Connects to the QRShield API that runs on the user's own computer. Replace with your hosted API origin before publishing. |
| Optional `http://*/*`, `https://*/*` | Needed so page checks can read link addresses, visible text URLs and image URLs on pages the user visits, and so link warnings can catch dangerous top-level navigations. Requested only when the user enables these features. |

Other form answers:

- **Single purpose**: "QRShield checks links and QR codes for safety and warns the user before they open a risky destination."
- **Remote code**: No. All JavaScript is inside the package.
- **Data usage**: declare website content (link addresses, visible text URLs, image URLs) and user activity (only the links scanned and warnings shown). State that data is sent only to the QRShield API to produce a result, is not sold, and is not used for advertising. Leave boxes that do not apply unchecked.
- **Certified by a third party**: No.

## Privacy policy text (short version)

Use this as a base and fill in contact details and the hosted API address:

> QRShield checks links and QR codes before you open them. When you scan a link, image or
> QR code, or turn on automatic page checks, QRShield sends the link address, visible text
> URLs and image URLs to the QRShield API to produce a safety result. It does not read form
> fields, passwords or page input. It does not open links, send messages or make payments.
> Scan history stays on your device unless you create an account. QRShield does not sell
> data, does not use it for advertising, and does not use remote code. Contact: <your email>.

## Chrome Web Store

1. Sign in to the [Chrome Web Store Developer Dashboard](https://chrome.google.com/webstore/devconsole) and pay the one-time 5 USD fee.
2. Click **New item** and upload the ZIP.
3. Open the **Store listing** tab: description, category, language, icon, screenshots, promo images, and the privacy policy URL.
4. Open the **Privacy practices** tab: paste the single purpose, permission reasons, data usage and privacy policy URL.
5. Open the **Distribution** tab: choose visibility (public, unlisted or private testers).
6. Submit for review. Review can take a few days. Check the email linked to your account for questions.

## Microsoft Edge Add-ons

1. Sign in to [Partner Center](https://partner.microsoft.com/dashboard/microsoftedge/overview). The Edge program is free.
2. Create a new extension submission and upload the same ZIP.
3. Fill the listing: name, short description, description, screenshots, store icon and privacy policy URL.
4. Paste the same permission reasons and data usage answers where asked.
5. Choose markets and visibility, then submit. Review usually takes a few days.

## Where the website link goes

The home page has one **Download extension** button. Change it after the listing is live:

- In `web/app.js`, the landing section links to `/downloads/qrshield-extension.zip`.
- Replace that `href` with your Chrome Web Store URL. If you also publish on Edge, add a second button with the Edge Add-ons URL.
- Keep the existing step-by-step install text only for the local ZIP route. For store links, replace it with "Click Add to Chrome / Get" and "Click Allow when the extension asks for access".
- Also add the store links in `README.md` under "Browser extension" and in the site footer if you want them on every page.

Store URLs look like `https://chromewebstore.google.com/detail/<slug>/<extension-id>` and
`https://microsoftedge.microsoft.com/addons/detail/<slug>/<product-id>`.
