# Architecture diagrams

Layered PNGs match the repo’s original README format (`![Architecture Diagram](...)`, `![ERD](...)`) and live at:

- [`react-with-flask/src/assets/architecture.png`](../../react-with-flask/src/assets/architecture.png)
- [`react-with-flask/src/assets/erd.png`](../../react-with-flask/src/assets/erd.png)

Copies also in this folder. Content is post-revamp (AuthProvider, blueprints, personal-first).

Regenerate:

```bash
python3 docs/diagrams/render_architecture_pngs.py
```

Optional Mermaid sources (same topics) remain as `.mmd` / `.svg` for editing outside the PNG style.
