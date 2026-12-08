# WLED Pixel Finder

A mobile-friendly local web app for identifying physical WLED pixel numbers and building named WLED segments while standing in front of your lights.

![WLED Pixel Finder icon](assets/wled-pixel-finder-icon.png)

## Features

- Reads the configured pixel count from WLED.
- Lights one physical pixel using WLED's DDP realtime protocol.
- Forward/back controls, automatic scanning, adjustable brightness, and 10/50/100 interval markers.
- Multiple remembered WLED controllers.
- Named physical-location markers per controller.
- Hidden-pixel tracking and `ledmap.json` export.
- Segment Builder with inclusive endpoints, range preview, reverse direction, and append/replace modes.
- Restores the WLED state captured at connection time.
- All app data stays in the browser on your local network.

## Unraid installation

### Install from the template URL

1. In Unraid, open **Docker** and select **Add Container**.
2. Switch to **Template repositories** / **Add template URL** (the wording depends on the Unraid version).
3. Use this raw template URL:

   `https://raw.githubusercontent.com/GrimIock-v1/wled-pixel-finder/main/templates/wled-pixel-finder.xml`

4. Keep the default container port `8765`, choose any unused host port, then apply.
5. Open the WebUI at `http://YOUR-UNRAID-IP:8765`.

If your Unraid UI does not accept a single template URL, download [the XML template](https://raw.githubusercontent.com/GrimIock-v1/wled-pixel-finder/main/templates/wled-pixel-finder.xml), place it in `/boot/config/plugins/dockerMan/templates-user/`, and use **Add Container** to select it.

### Manual Docker command

```bash
docker run -d \
  --name wled-pixel-finder \
  --restart unless-stopped \
  -p 8765:8765 \
  ghcr.io/grimiock-v1/wled-pixel-finder:latest
```

No persistent volume is required: controller addresses, landmarks, hidden pixels, and draft segments are stored in the browser that you use to open the app.

## WLED settings

On each controller, go to **Config → Sync Interfaces → Realtime** and enable **Receive UDP realtime**. DDP uses UDP port `4048`; ensure that the Unraid host can reach the controller on that port and over HTTP.

Recommended realtime settings:

| Setting | Value |
|---|---|
| Receive UDP realtime | Enabled |
| Use main segment only | Disabled |
| Respect LED Maps | Disabled while finding hidden physical pixels |
| Realtime LED offset | 0 |
| Timeout | 2500 ms |

Save your current WLED layout/preset and back up any existing LED map before applying changes. Segment stop values in WLED are exclusive; this app converts the inclusive last-pixel value automatically.

## Development

Run without Docker:

```bash
python app/server.py
```

Then open <http://localhost:8765>. Run the dependency-free tests with:

```bash
python -m unittest discover -s tests -v
```

The GitHub Actions workflow builds `linux/amd64` and `linux/arm64` images and publishes them to GHCR on pushes to `main` and version tags. Pull requests build without publishing.

## Security and testing notes

The server accepts private/link-local/loopback IP addresses and local hostnames and proxies only WLED `/json/*` paths. There are no bundled credentials or telemetry.

Packet construction, frame mapping, input validation, static serving, XML parsing, and browser JavaScript syntax are tested locally. The app has **not** been tested against the author's physical Digi-Quad or Digi-Uno, nor has the Unraid template been installed on a live Unraid host. Test with a saved WLED preset first.

## Links

- Container: `ghcr.io/grimiock-v1/wled-pixel-finder:latest`
- [Unraid template](https://raw.githubusercontent.com/GrimIock-v1/wled-pixel-finder/main/templates/wled-pixel-finder.xml)
- [Unraid icon](https://raw.githubusercontent.com/GrimIock-v1/wled-pixel-finder/main/assets/wled-pixel-finder-icon.png)
