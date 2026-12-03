# NovelCraft AI — AI-Powered Novel Writing Workspace

NovelCraft AI is a full-stack web application for planning and writing novels. Writers can register, create private books, draft chapters, manage a character cast, and request story suggestions from a Google Gemini model. The application stores working data in Supabase PostgreSQL and uses Supabase Auth for account and session management.

## Problem Statement

Writers often keep story ideas, character details, chapters and draft prompts in separate tools. This makes it difficult to maintain continuity and organise a growing manuscript. NovelCraft AI brings these activities into a single authenticated workspace, with an AI co-writer available for optional creative assistance.

## Objectives

- Provide a responsive and easy-to-use novel-writing workspace.
- Allow users to register, sign in and manage a private collection of books.
- Support chapter creation, editing and persistent storage.
- Support character creation, reading, updating and deletion.
- Integrate a server-side Gemini API for story assistance.
- Store AI prompts and generated drafts in Supabase for later reference.
- Enforce user-level data privacy with PostgreSQL Row Level Security (RLS).

## Features

- **Authentication:** Supabase email/password registration, login, logout and password reset.
- **Dashboard / bookshelf:** create books and view the user's saved collection and writing statistics.
- **Writing desk:** create and edit chapters, search chapters, track word and character counts, use text-size/focus controls, and save to PostgreSQL.
- **Character Forge:** create, search, view, update and delete characters associated with a book. Each character card has a “Write with AI” action that opens AI Story Studio with that character and its book selected.
- **Connected character context:** AI Story Studio loads the selected book’s saved characters from Supabase. Writers can select or deselect cast members; their role, personality and background are added to the Gemini prompt as story canon to help keep dialogue and events consistent.
- **Writing desk cast panel:** the manuscript editor shows characters belonging to the open book, lets writers insert a character name at the cursor, and opens AI Studio with a chosen character preselected.
- **AI Story Studio:** generate synopses, chapter drafts, scenes, character concepts and rewrites with Gemini using the selected book and character context.
- **AI History:** read previously saved prompts and AI responses.
- **Responsive UI:** layouts adapt to desktop, tablet and mobile screen sizes.

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | HTML5, CSS3, JavaScript | Screens, forms, navigation and browser-side data operations |
| UI styling | Custom CSS, Google Fonts | Open Shelf theme, responsive layouts and motion |
| Backend | Python 3, Flask | Application routes and protected AI-generation endpoint |
| Database | Supabase PostgreSQL | Persistent user, book, chapter, character and AI-history data |
| Authentication | Supabase Auth | Email/password identity, login and session tokens |
| Database access | Supabase JavaScript SDK v2 and Python client | Browser and server communication with Supabase |
| AI integration | Google Gemini API via `google-genai` | Text generation for writing assistance |
| Configuration | `python-dotenv` | Server-side environment variables |

## Frontend Architecture and Technologies

The frontend is implemented with Jinja-rendered HTML templates, custom CSS and browser JavaScript. Supabase JS v2 is loaded by authenticated pages. The browser retrieves the current Supabase session and uses the session-bound client for authenticated CRUD operations. The publishable Supabase key is used only as a public client key; Row Level Security protects private records.

Main pages:

- `templates/index.html` — landing page
- `templates/signup.html` — account registration
- `templates/login.html` — login and password-reset request
- `templates/reset-password.html` — password update after email recovery
- `templates/dashboard.html` — bookshelf and book creation
- `templates/editor.html` — chapter editor
- `templates/characters.html` — character management
- `templates/ai-studio.html` — AI writing tool
- `templates/ai-history.html` — saved AI generations

## Backend Architecture and Technologies

Flask serves the HTML templates and provides JSON endpoints. The `/api/ai/generate` endpoint receives the prompt, action type, optional book ID and Supabase access token. It verifies the token with Supabase Auth before calling Gemini. The generated output is returned to the browser and saved to `ai_history` using the user's JWT, allowing Supabase RLS to remain active.

The backend does not store user passwords. Authentication is handled by Supabase Auth. Book, chapter and character CRUD operations are sent to Supabase from the authenticated browser client. For AI generation, the browser loads characters filtered by the selected `novel_id` under RLS, then sends the selected character profiles as context in the authenticated generation request. A direct “Write with AI” link passes `novel_id` and `character_id` so the AI Studio can preselect the intended story and character.

## Supabase Database Integration

The connected project URL is configured in `static/supabase-config.js`. The file contains a Supabase **publishable** key intended for browser use. The server reads `SUPABASE_URL` and `SUPABASE_KEY` from `.env`; `SUPABASE_KEY` is prefilled with the same project's public publishable key. Never use a `service_role` or secret key in browser JavaScript.

### Database tables

| Table | Important columns | Purpose |
|---|---|---|
| `profiles` | `id`, `username`, `email`, `created_at` | Profile row created from Supabase Auth registration |
| `novels` | `id`, `user_id`, `title`, `genre`, `description`, `synopsis`, `status`, `created_at` | User-owned books |
| `chapters` | `id`, `novel_id`, `chapter_number`, `title`, `content`, `created_at`, `updated_at` | Chapters belonging to a book |
| `characters` | `id`, `novel_id`, `name`, `role`, `personality`, `background`, `created_at` | Character profiles belonging to a book |
| `ai_history` | `id`, `user_id`, `novel_id`, `prompt`, `response`, `action_type`, `created_at` | Saved AI prompts and outputs |

Run [`supabase/schema.sql`](supabase/schema.sql) in Supabase Dashboard → SQL Editor. It creates the tables, indexes, profile trigger, update timestamp trigger, RLS policies and grants. Keep RLS enabled. Chapters and characters inherit access through their parent novel; a user can only read or modify records belonging to their own books.

## Authentication and Authorization

- Registration and login use Supabase Auth email/password methods.
- The signup page stores the entered username in Auth user metadata.
- A database trigger creates the corresponding `profiles` row.
- Authenticated pages check for a valid current session and redirect unauthenticated users to `/login`.
- RLS uses `auth.uid()` to scope profiles, novels and AI history to the signed-in user.
- Chapter and character policies check ownership of the related novel.
- The AI endpoint validates the supplied access token before generating or saving content.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Landing page |
| GET | `/signup` | Registration page |
| GET | `/login` | Login page |
| GET | `/reset-password` | Password update page |
| GET | `/dashboard` | Authenticated bookshelf UI |
| GET | `/editor?id=<novel_uuid>` | Writing desk for a selected book |
| GET | `/characters` | Character Forge |
| GET | `/ai-studio` | AI Story Studio |
| GET | `/ai-history` | Saved AI-generation history |
| GET | `/api/health` | Flask health check |
| POST | `/api/ai/generate` | Authenticated Gemini text generation and history saving |
| GET | `/api/test-db` | Checks that the backend can initialise the Supabase client |

### AI endpoint request example

```json
{
  "prompt": "Write an opening scene for a fantasy novel set in a floating city.",
  "action_type": "scene",
  "novel_id": "optional-book-uuid"
}
```

Send the signed-in user's Supabase access token in the HTTP `Authorization: Bearer <access_token>` header. The response contains `generated_text`, `model` and `history_saved`. The `prompt` field may include the selected book title, selected character profiles and character-consistency guidance in addition to the writer’s request.

## AI Integration Details

- **Provider:** Google AI / Gemini API.
- **SDK:** `google-genai` Python package.
- **Default model configured:** `gemini-3.5-flash-lite` (overridable with `GEMINI_MODEL`).
- **Integration type:** online AI API, called from the Flask backend.
- **API documentation:** [Gemini API documentation](https://ai.google.dev/gemini-api/docs) and [Python SDK quickstart](https://ai.google.dev/gemini-api/docs/quickstart?lang=python).
- **API key storage:** `GEMINI_API_KEY` is held in the server `.env` file only. It is not sent to the browser or committed to GitHub.

Sample input: `Write a short opening scene for a fantasy novel about a lighthouse that predicts storms.`

Sample output shape: generated prose returned in the `generated_text` field. Exact generated text changes with the prompt and model version.

## Project Folder Structure

```text
NovelCraft_AI_Dreamlike/
├── app.py
├── supabase_client.py
├── requirements.txt
├── README.md
├── START_HERE.txt
├── .env.example
├── .gitignore
├── supabase/
│   └── schema.sql
├── static/
│   ├── style.css
│   ├── supabase-config.js
│   └── images/
└── templates/
    ├── index.html
    ├── signup.html
    ├── login.html
    ├── reset-password.html
    ├── dashboard.html
    ├── editor.html
    ├── characters.html
    ├── ai-studio.html
    └── ai-history.html
```

## Installation and Setup Instructions (Windows / VS Code)

1. Install Python 3.10 or newer.
2. Extract the project ZIP and open the `NovelCraft_AI_Dreamlike` folder in VS Code.
3. Copy `.env.example` to `.env`.
4. The `.env.example` already includes the linked Supabase project URL and its public publishable key. Add your own `GEMINI_API_KEY` and change the Supabase values only when switching projects.
5. In Supabase Dashboard → SQL Editor, run `supabase/schema.sql` once.
6. In the VS Code terminal run:

```powershell
py -m venv venv
..\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

7. Open `http://127.0.0.1:5000` in a browser, register, and sign in. If email confirmation is enabled, verify the registration email first.
8. Create a book on the Dashboard before adding chapters or characters. Open AI Story Studio after adding the Gemini key to `.env`.
9. In Character Forge, save characters against a book. Use “Write with AI” on a character card, or open AI Studio and choose the book and cast members to include in story generation. In the editor, use the Story cast panel to insert character names or open AI Studio with a character preselected.

If PowerShell blocks virtual-environment activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again.

## Environment Variables Configuration

| Variable | Required | Description |
|---|---|---|
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_KEY` | Yes | Supabase publishable/anon key for server-side client initialisation |
| `GEMINI_API_KEY` | For AI features | Google AI Studio API key |
| `GEMINI_MODEL` | No | Model ID; defaults to `gemini-3.5-flash-lite` |
| `FLASK_DEBUG` | No | Flask debug mode; use `false` outside local development |
| `PORT` | No | Flask port; defaults to `5000` |

Do not commit `.env`. Do not publish Gemini credentials or Supabase secret/service-role keys. The included `.gitignore` excludes `.env` and Python virtual environments.

## Application Screenshots

### Home Page
![Home Page](screenshots/01-home.png)

### Login Page
![Login](screenshots/02-login.png)

### Dashboard
![Dashboard](screenshots/03-dashboard.png)

### Writing Desk
![Writing Desk](screenshots/04-writing-desk.png)

### Character Forge
![Character Forge](screenshots/05-character-forge.png)

### AI Story Studio
![AI Studio](screenshots/06-ai-studio.png)

### AI History
![AI History](screenshots/07-ai-history.png)

The ZIP includes decorative book/character image assets in `static/images/`; capture screenshots from the running application rather than using only design mockups.

## Deployment Details

The included Flask command is intended for local development. For deployment, use a production WSGI server (for example, Gunicorn), configure environment variables through the hosting provider, enable HTTPS, configure Supabase Auth site and redirect URLs for the deployed domain, and retest email confirmation, password reset, RLS, CRUD and AI generation. No hosted deployment URL is included in this ZIP.

## Testing Checklist

- [ ] Register a new user and confirm the profile trigger creates a profile row.
- [ ] Sign in and sign out.
- [ ] Request password reset and update the password from the email link.
- [ ] Create a novel and verify it persists after refresh.
- [ ] Create and update chapters and verify the database rows.
- [ ] Create, edit and delete characters and verify the database rows.
- [ ] Generate AI content and verify the history entry is saved.
- [ ] Confirm one user cannot access another user's data.
- [ ] Test the responsive layout at desktop and mobile widths.

## Future Enhancements

- Autosave and version history for chapters.
- Rich-text editing and manuscript export to PDF/DOCX.
- Character relationship maps and world-building notes.
- AI suggestions based on selected text and book context.
- Collaborative writing and production hosting.

## References

- [Supabase Documentation](https://supabase.com/docs)
- [Supabase Auth Documentation](https://supabase.com/docs/guides/auth)
- [Supabase Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [Gemini API Documentation](https://ai.google.dev/gemini-api/docs)
- [Google Gen AI Python SDK](https://github.com/googleapis/python-genai)
- [Flask Documentation](https://flask.palletsprojects.com/)

---

**NovelCraft AI — Write the book only you can write.**
