# LeadPulse AI frontend

Just want to see it? Double-click LeadPulse.html (works offline, no setup).

Developing it (React + Vite):

    npm install
    npm run dev      # http://localhost:5173
    npm run build    # writes ONE self-contained dist/index.html

Do not double-click the project's own index.html: it is the dev entry and
stays blank when opened from disk. Use npm run dev, or open dist/index.html
after npm run build.

Files
- src/score.js  demo scoring + sample leads. Replace score() with the real API call.
- src/App.jsx   components (Detail, AddLead, App)
- src/App.css   styles, light and dark themes
