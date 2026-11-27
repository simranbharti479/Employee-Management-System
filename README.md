# Employee Hub – Full-Stack Project

A beginner-friendly full-stack Employee Management application built with Python Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Admin login with hashed password
- Dashboard with employee, department and payroll summaries
- Add, edit, delete, search and filter employee records
- Export employee records to CSV
- Snake Game with saved scores and leaderboard
- Responsive layout for desktop and mobile
- SQLite database created automatically

## Project structure
```
employee_hub/
├── app.py
├── requirements.txt
├── employee_hub.db       # created automatically on first run
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── employees.html
│   └── game.html
└── static/
    ├── style.css
    ├── app.js
    └── game.js
```

## Run on Replit
1. Create a new **Python** Repl.
2. Upload the contents of this project, keeping the `templates` and `static` folders.
3. Replit should install packages from `requirements.txt`. If it does not, open the Shell and run:
   `pip install -r requirements.txt`
4. Run `python app.py` (or press Run if your Replit run command is configured).
5. Open the web preview.

## Demo login
- Username: `admin`
- Password: `admin123`

Change the demo credentials before using real information. This is an educational project, not a production-ready HR system.

## Important deployment note
Set a strong `SECRET_KEY` environment variable in Replit Secrets before publishing. The demo admin account is created automatically on first database initialization. Do not use real employee personal data in a public demo.
