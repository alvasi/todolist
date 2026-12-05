#!/usr/bin/env python3
"""Render architecture.png + erd.png in the existing dark layered-box style."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "react-with-flask" / "src" / "assets"
DOCS_DIR = Path(__file__).resolve().parent

BG = (12, 12, 12)
FG = (245, 245, 245)
MUTED = (170, 170, 170)
BORDER = (230, 230, 230)
BOX_BG = (18, 18, 18)
ACCENT = (200, 245, 66)  # lime hint for section titles only


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def rounded_box(draw: ImageDraw.ImageDraw, xy, radius=10, fill=BOX_BG, outline=BORDER, width=2):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=fnt)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_centered(draw, cx, y, text, fnt, fill=FG):
    w, h = text_size(draw, text, fnt)
    draw.text((cx - w / 2, y), text, font=fnt, fill=fill)
    return h


def draw_wrapped_list(draw, x, y, items, fnt, max_width, line_gap=6, fill=FG):
    cur_y = y
    for item in items:
        draw.text((x, cur_y), item, font=fnt, fill=fill)
        _, h = text_size(draw, item, fnt)
        cur_y += h + line_gap
    return cur_y


def render_architecture() -> Path:
    W, H = 900, 1180
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    title_f = font(28, bold=True)
    section_f = font(20, bold=True)
    body_f = font(15)
    small_f = font(13)
    mono_f = font(14)

    y = 28
    y += draw_centered(draw, W / 2, y, "Application Architecture", title_f) + 8
    y += draw_centered(draw, W / 2, y, "time to lock in — post-revamp", small_f, MUTED) + 24

    # Frontend layer
    layer1 = (40, y, W - 40, y + 340)
    rounded_box(draw, layer1)
    draw.text((60, y + 16), "Frontend — React + Vite  :5173", font=section_f, fill=ACCENT)
    draw.text((60, y + 48), "AuthProvider  ·  api/client  ·  hooks (useTasks)", font=body_f, fill=MUTED)

    # pages
    pages = [
        ("Login", 60, y + 90),
        ("Register", 210, y + 90),
        ("Dashboard", 360, y + 90),
    ]
    for label, px, py in pages:
        rounded_box(draw, (px, py, px + 130, py + 48), radius=8)
        tw, th = text_size(draw, label, body_f)
        draw.text((px + (130 - tw) / 2, py + (48 - th) / 2), label, font=body_f, fill=FG)

    # components box
    rounded_box(draw, (60, y + 160, W - 60, y + 310), radius=8)
    draw.text((80, y + 172), "Dashboard components", font=body_f, fill=MUTED)
    comps = [
        "BrandMark · DashboardHeader · BottomNav · Banner · Modal",
        "TaskCard · FilterPills · ActiveFilters · ActiveSort",
        "AddTaskModal · EditTaskModal · FilterModal · SortModal",
    ]
    draw_wrapped_list(draw, 80, y + 204, comps, mono_f, W - 160, line_gap=10)

    # arrow
    ay = y + 350
    draw.line((W / 2, ay, W / 2, ay + 36), fill=BORDER, width=2)
    draw.polygon([(W / 2 - 8, ay + 36), (W / 2 + 8, ay + 36), (W / 2, ay + 48)], fill=BORDER)
    draw_centered(draw, W / 2 - 90, ay + 8, "HTTP + cookie session", small_f, MUTED)
    draw_centered(draw, W / 2 + 90, ay + 8, "JSON", small_f, MUTED)

    y = ay + 56

    # Backend layer
    layer2 = (40, y, W - 40, y + 360)
    rounded_box(draw, layer2)
    draw.text((60, y + 16), "Backend API — Flask  :5001", font=section_f, fill=ACCENT)
    draw.text((60, y + 48), "create_app() registers blueprints  ·  CORS  ·  SECRET_KEY gate", font=body_f, fill=MUTED)

    # blueprints
    bps = [
        ("auth", ["/api/register", "/api/login", "/api/me", "/api/logout"], 60),
        ("tasks", ["/api/todos", "CRUD · filter", "sort · pagination"], 320),
        ("teams", ["/api/teams", "(API only;", "UI chrome hidden)"], 580),
    ]
    for name, lines, bx in bps:
        rounded_box(draw, (bx, y + 90, bx + 240, y + 230), radius=8)
        draw.text((bx + 16, y + 102), name, font=section_f, fill=FG)
        draw_wrapped_list(draw, bx + 16, y + 136, lines, mono_f, 200, line_gap=8)

    # middleware / shared
    rounded_box(draw, (60, y + 250, W - 60, y + 330), radius=8)
    draw.text((80, y + 262), "Shared", font=body_f, fill=MUTED)
    shared = "auth_session (@login_required)   ·   db.py (psycopg pool + bcrypt)   ·   personal_team_id default on create"
    draw.text((80, y + 292), shared, font=mono_f, fill=FG)

    ay = y + 370
    draw.line((W / 2, ay, W / 2, ay + 36), fill=BORDER, width=2)
    draw.polygon([(W / 2 - 8, ay + 36), (W / 2 + 8, ay + 36), (W / 2, ay + 48)], fill=BORDER)
    draw_centered(draw, W / 2 - 70, ay + 8, "SQL", small_f, MUTED)
    draw_centered(draw, W / 2 + 70, ay + 8, "rows", small_f, MUTED)

    y = ay + 56

    # Database layer
    layer3 = (40, y, W - 40, y + 180)
    rounded_box(draw, layer3)
    draw.text((60, y + 16), "Database — PostgreSQL  :5431→5432", font=section_f, fill=ACCENT)
    draw.text((60, y + 48), "Personal-first product path; schema remains team-capable", font=body_f, fill=MUTED)
    tables = "users  ·  teams  ·  team_members  ·  tasks  ·  task_collaborators"
    draw.text((60, y + 90), tables, font=mono_f, fill=FG)
    draw.text((60, y + 120), "users.personal_team_id → teams(is_personal)  ·  indexes enabled", font=mono_f, fill=MUTED)

    out = OUT_DIR / "architecture.png"
    img.save(out, "PNG")
    img.save(DOCS_DIR / "architecture.png", "PNG")
    return out


def table_box(draw, x, y, w, h, title, fields, title_f, body_f):
    rounded_box(draw, (x, y, x + w, y + h), radius=8)
    draw.rectangle((x, y, x + w, y + 34), fill=(28, 28, 28))
    draw.text((x + 12, y + 8), title, font=title_f, fill=FG)
    draw.line((x, y + 34, x + w, y + 34), fill=BORDER, width=1)
    cy = y + 44
    for field in fields:
        draw.text((x + 12, cy), field, font=body_f, fill=FG)
        cy += 20


def render_erd() -> Path:
    W, H = 980, 820
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    title_f = font(26, bold=True)
    section_f = font(16, bold=True)
    body_f = font(13)
    small_f = font(12)

    draw_centered(draw, W / 2, 20, "Database Design (ERD)", title_f)
    draw_centered(draw, W / 2, 54, "personal-first path uses users.personal_team_id; team UI deferred", small_f, MUTED)

    # users
    table_box(
        draw, 40, 100, 280, 210, "users",
        [
            "id (PK)",
            "username",
            "password_hash  ← bcrypt",
            "alias",
            "user_colour",
            "personal_team_id (FK)",
            "created_at",
        ],
        section_f, body_f,
    )

    # teams
    table_box(
        draw, 360, 100, 260, 190, "teams",
        [
            "id (PK)",
            "team_name",
            "team_description",
            "is_personal",
            "created_by_id (FK)",
            "created_at",
        ],
        section_f, body_f,
    )

    # team_members
    table_box(
        draw, 660, 100, 280, 170, "team_members",
        [
            "id (PK)",
            "team_id (FK)",
            "user_id (FK)",
            "team_role",
            "joined_at",
        ],
        section_f, body_f,
    )

    # tasks
    table_box(
        draw, 120, 420, 340, 280, "tasks",
        [
            "id (PK)",
            "title",
            "task_description",
            "due_date",
            "task_status",
            "task_priority",
            "is_private",
            "created_by_id (FK)",
            "updated_by_id (FK)",
            "team_id (FK)",
            "created_at / updated_at",
        ],
        section_f, body_f,
    )

    # task_collaborators
    table_box(
        draw, 540, 450, 300, 190, "task_collaborators",
        [
            "id (PK)",
            "task_id (FK)",
            "user_id (FK)",
            "permission",
            "added_by_id",
            "created_at",
        ],
        section_f, body_f,
    )

    # relationship arrows
    def arrow(x1, y1, x2, y2, label=None):
        draw.line((x1, y1, x2, y2), fill=BORDER, width=2)
        # arrow head
        import math
        angle = math.atan2(y2 - y1, x2 - x1)
        ah = 10
        draw.polygon(
            [
                (x2, y2),
                (x2 - ah * math.cos(angle - 0.4), y2 - ah * math.sin(angle - 0.4)),
                (x2 - ah * math.cos(angle + 0.4), y2 - ah * math.sin(angle + 0.4)),
            ],
            fill=BORDER,
        )
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            draw.text((mx + 4, my - 14), label, font=small_f, fill=MUTED)

    # users.personal_team_id -> teams
    arrow(320, 200, 360, 180, "personal_team_id")
    # users -> team_members
    arrow(320, 150, 660, 150)
    # teams -> team_members
    arrow(620, 180, 660, 180)
    # users -> tasks (created_by)
    arrow(180, 310, 220, 420, "created_by")
    # teams -> tasks
    arrow(480, 290, 320, 420, "team_id")
    # tasks -> collaborators
    arrow(460, 520, 540, 520)
    # users -> collaborators
    arrow(320, 280, 540, 500, "user_id")

    out = OUT_DIR / "erd.png"
    img.save(out, "PNG")
    img.save(DOCS_DIR / "erd.png", "PNG")
    return out


if __name__ == "__main__":
    a = render_architecture()
    e = render_erd()
    print(a)
    print(e)
