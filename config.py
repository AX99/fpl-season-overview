"""
Application-wide constants.
All other modules import from here — never define constants elsewhere.
"""

FPL_BASE      = "https://fantasy.premierleague.com/api"
REQUEST_DELAY = 0.15   # seconds between API calls

# Animation sub-frames between each GW for smooth drawing effect
INTERP_STEPS = 8
GW_ANIM_MS   = 600
FRAME_MS     = GW_ANIM_MS // INTERP_STEPS

# PL lion badge URLs.
# Variable suffix = which UI MODE they are used in (not the lion colour).
# DARK mode  → lion-light.svg  (light-coloured lion, visible on dark background)
# LIGHT mode → lion-dark.svg   (dark-coloured  lion, visible on light background)
PL_LOGO_DARK  = "https://logo.premierleague.com/img/lion-light.svg"
PL_LOGO_LIGHT = "https://logo.premierleague.com/img/lion-dark.svg"

MANAGER_ID_HELP = """
**How to find your FPL Manager ID**

1. Go to [fantasy.premierleague.com](https://fantasy.premierleague.com) and log in.
2. Click **Points** in the top navigation menu.
3. Look at the page URL — it will look like:
   `fantasy.premierleague.com/entry/`**1234567**`/event/38`
4. The number between `/entry/` and `/event/` is your Manager ID.

Enter that number below.
"""

PALETTE = [
    "#3b82f6", "#ef4444", "#10b981", "#f59e0b", "#8b5cf6",
    "#ec4899", "#06b6d4", "#84cc16", "#f97316", "#6366f1",
    "#14b8a6", "#e11d48", "#0ea5e9", "#d97706", "#7c3aed",
    "#059669", "#dc2626", "#2563eb",
]
