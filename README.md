# Shift Content Web App

A modern content generation and scheduling tool built with **FastAPI**, **React**, and **Google Gemini 2.0**.

## Features

- **Multi-Strategy Generation**: Build in Public (Daily Log), Thought Leadership (Idea), Sales (PAS).
- **Smart Queue System**: Background worker processes drafts (1 per 5 mins) to respect API rate limits.
- **Typefully Integration**: Automatically drafts tweets to your Typefully account.
- **Adaptive Tone**: "Soft Leadership" style with varied sentence structures.

## Tech Stack

- **Backend**: Python, FastAPI, SQLite, AsyncIO
- **Frontend**: React, Tailwind CSS, Vite
- **AI**: Gemini 2.0 Flash (via `google-generativeai`)

## Local Development

1. **Backend**
   ```bash
   pip install -r requirements.txt
   python -m uvicorn webapp.main:app --reload --port 8080
   ```

2. **Frontend**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Deployment

- **Backend**: Ready for Railway/Heroku (uses `Procfile`).
- **Frontend**: Ready for Vercel (uses `vercel.json`).
