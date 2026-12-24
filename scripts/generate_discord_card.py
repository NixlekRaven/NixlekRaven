import io
import json
import os
import textwrap
import urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

USER_ID = "1188833804857655357"
BACKGROUND_URL = "https://i.imgur.com/K32Agfw.jpeg"
API_URL = f"https://api.lanyard.rest/v1/users/{USER_ID}"
OUTPUT = "discord-presence.png"
W, H = 1000, 300

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "NIXLEK-GitHub-Profile/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read()

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def crop_cover(image, size):
    image = image.convert("RGB")
    scale = max(size[0] / image.width, size[1] / image.height)
    image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    left = (image.width - size[0]) // 2
    top = (image.height - size[1]) // 2
    return image.crop((left, top, left + size[0], top + size[1]))

def shorten(value, limit):
    value = " ".join(str(value or "").split())
    return value if len(value) <= limit else value[:limit - 1].rstrip() + "…"

def main():
    payload = json.loads(fetch(API_URL))
    if not payload.get("success") or not payload.get("data"):
        raise RuntimeError("Lanyard did not return a monitored Discord presence.")
    data = payload["data"]
    user = data.get("discord_user") or {}
    username = user.get("global_name") or user.get("display_name") or user.get("username") or "NIXLEK"
    status = (data.get("discord_status") or "offline").lower()
    status_labels = {"online": "ONLINE", "idle": "IDLE", "dnd": "DO NOT DISTURB", "offline": "OFFLINE"}
    status_colors = {"online": (67, 210, 125), "idle": (250, 190, 65), "dnd": (240, 75, 85), "offline": (135, 140, 150)}

    background = crop_cover(Image.open(io.BytesIO(fetch(BACKGROUND_URL))), (W, H)).convert("RGBA")
    # Darken the full image and add a stronger left-to-right readability gradient.
    tint = Image.new("RGBA", (W, H), (8, 8, 14, 90))
    background = Image.alpha_composite(background, tint)
    gradient = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gradient)
    for x in range(W):
        alpha = int(175 * (1 - x / W) + 25)
        gd.line((x, 0, x, H), fill=(5, 5, 12, alpha))
    background = Image.alpha_composite(background, gradient)
    draw = ImageDraw.Draw(background)

    # Purple accent frame and restrained corner details.
    draw.rounded_rectangle((2, 2, W - 3, H - 3), radius=25, outline=(151, 89, 255, 210), width=3)
    draw.rounded_rectangle((36, 34, 188, 186), radius=24, fill=(14, 12, 24, 185), outline=(166, 110, 255, 230), width=2)

    avatar = None
    avatar_hash = user.get("avatar")
    user_id = user.get("id", USER_ID)
    if avatar_hash:
        extension = "gif" if str(avatar_hash).startswith("a_") else "png"
        try:
            avatar = Image.open(io.BytesIO(fetch(f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.{extension}?size=256"))).convert("RGBA")
        except Exception:
            avatar = None
    if avatar is not None:
        avatar = crop_cover(avatar, (128, 128)).convert("RGBA")
        mask = Image.new("L", (128, 128), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 127, 127), fill=255)
        background.paste(avatar, (46, 46), mask)
    else:
        draw.ellipse((48, 46, 174, 172), fill=(65, 45, 100, 255))
        draw.text((88, 84), "N", font=font(48, True), fill=(255, 255, 255, 255))

    # Status indicator.
    draw.ellipse((145, 143, 181, 179), fill=(10, 10, 16, 255))
    draw.ellipse((151, 149, 175, 173), fill=status_colors.get(status, status_colors["offline"]))

    draw.text((218, 43), "LIVE DISCORD PRESENCE", font=font(17, True), fill=(202, 174, 255, 255))
    draw.text((216, 75), shorten(username, 28), font=font(43, True), fill=(255, 255, 255, 255))
    draw.rounded_rectangle((218, 139, 430, 181), radius=20, fill=(18, 17, 27, 205), outline=status_colors.get(status, status_colors['offline']), width=1)
    draw.ellipse((234, 152, 250, 168), fill=status_colors.get(status, status_colors["offline"]))
    draw.text((262, 149), status_labels.get(status, status.upper()), font=font(17, True), fill=(255, 255, 255, 255))

    spotify = data.get("spotify") or {}
    activities = data.get("activities") or []
    activity_line = ""
    if spotify:
        activity_line = f"Listening to {spotify.get('song', 'Spotify')} — {spotify.get('artist', '')}"
    else:
        activity = next((a for a in activities if a.get("type") in (0, 1, 2, 3, 5)), None)
        if activity:
            kind = {0: "Playing", 1: "Streaming", 2: "Listening to", 3: "Watching", 5: "Competing in"}.get(activity.get("type"), "Using")
            activity_line = f"{kind} {activity.get('name', 'Discord')}"
            details = activity.get("details") or activity.get("state")
            if details:
                activity_line += f" · {details}"
    if not activity_line:
        activity_line = "No active Discord activity"
    draw.text((220, 211), shorten(activity_line, 78), font=font(19), fill=(238, 235, 245, 255))
    draw.text((W - 38, H - 36), "NIXLEK  /  BUILT BEYOND THE ORDINARY", font=font(12, True), fill=(218, 199, 255, 235), anchor="rs")

    background.convert("RGB").save(OUTPUT, "PNG", optimize=True)

if __name__ == "__main__":
    main()
