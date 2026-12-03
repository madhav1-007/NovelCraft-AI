# NovelCraft AI — AI-Powered Novel Writing Workspace

NovelCraft AI is a full-stack web application that gives writers one workspace to plan novels, manage characters, write chapters, and request AI-assisted drafts. It uses **Flask** for server-side routes, **Supabase Auth and PostgreSQL** for accounts and persistent user data, and **GroqCloud** for AI text generation.

> **Live application:** Add your current Render service URL here (for example, `https://novelcraft-ai.onrender.com`).  
> **GitHub repository:** https://github.com/madhav1-007/NovelCraft-AI

## 1. Problem Statement

Writers often keep story ideas, character details, chapters, and draft prompts in separate tools. This can make it difficult to maintain character continuity and organise a growing manuscript. NovelCraft AI brings these activities into one authenticated writing workspace, with an AI co-writer available for optional creative assistance.

## 2. Objectives

- Provide a responsive workspace for planning and writing novels.
- Allow users to register, sign in, and manage their own books.
- Support chapter creation, editing, and persistent storage.
- Support character creation, viewing, updating, searching, and deletion.
- Use a server-side Groq API for story generation and writing assistance.
- Save AI prompts and generated drafts in Supabase PostgreSQL.
- Apply Supabase Row Level Security (RLS) so users can access only their own records.

## 3. Project Features

- **User authentication:** registration, login, logout, password-reset flow, and Supabase session handling.
- **Dashboard / bookshelf:** create and view novels and see writing statistics.
- **Writing desk:** manage chapters, write and edit manuscript content, and save changes to the database.
- **Character Forge:** create, search, edit, and delete characters associated with a novel.
- **Character-to-AI connection:** select saved characters in AI Story Studio. Their names, roles, personalities, and backgrounds are supplied as story context to help the model maintain continuity.
- **Writing-desk cast panel:** view characters for the current book and insert character names into the manuscript.
- **AI Story Studio:** request synopses, scenes, chapter drafts, character concepts, and rewrites using the selected book and cast context.
- **AI History:** review saved prompts and generated responses.
- **Responsive design:** custom styling adapts the workspace to desktop and smaller screens.

## 4. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | HTML5, CSS3, JavaScript, Jinja templates | User interface, forms, navigation, and browser-side interactions |
| Styling | Custom CSS and Google Fonts | NovelCraft Open Shelf theme and responsive layout |
| Backend | Python 3 and Flask | Page routes and authenticated AI-generation endpoint |
| Database | Supabase PostgreSQL | Persistent profiles, novels, chapters, characters, and AI history |
| Authentication | Supabase Auth | User registration, login, and session tokens |
| Browser database client | Supabase JavaScript SDK | Authenticated CRUD operations from the browser |
| Server database client | Supabase Python client | Supabase client initialisation, token validation, and history insertion |
| AI provider | GroqCloud API | AI text generation |
| AI model | `openai/gpt-oss-20b` | Model used through Groq (configurable with `GROQ_MODEL`) |
| Python packages | `groq`, `supabase`, `Flask`, `python-dotenv`, `gunicorn` | AI SDK, database access, web server, configuration, and deployment |
| Hosting | Render | Hosted Flask web service |

## 5. Frontend Architecture and Technologies

The frontend uses Jinja-rendered HTML templates, custom CSS, and browser JavaScript. Authenticated pages use the Supabase JavaScript client to obtain the current session and perform user-scoped database operations. The Supabase publishable key in browser configuration is intended to be public; access to private rows is controlled by RLS policies.

Main templates:

- `templates/index.html` — landing page
- `templates/signup.html` — account registration
- `templates/login.html` — login and password-reset request
- `templates/reset-password.html` — password update flow
- `templates/dashboard.html` — bookshelf and novel creation
- `templates/editor.html` — manuscript / chapter editor
- `templates/characters.html` — Character Forge
- `templates/ai-studio.html` — AI Story Studio
- `templates/ai-history.html` — saved AI generations

## 6. Backend Architecture and Technologies

Flask serves the pages and exposes JSON endpoints. The `/api/ai/generate` endpoint:

1. Receives the writer's prompt, action type, optional novel ID, and Supabase access token.
2. Validates the signed-in user through Supabase Auth.
3. Calls Groq from the Flask server using the `groq` Python SDK and the model configured by `GROQ_MODEL`.
4. Returns the generated text and model information to the browser.
5. Saves the prompt and response to `ai_history` using the user's JWT so the database RLS policies remain in effect.

Book, chapter, and character CRUD operations are performed through the authenticated browser Supabase client. For AI writing, the AI Studio loads characters for the selected novel; the selected cast information is included in the prompt sent to Flask.

## 7. Supabase Database Integration

Supabase PostgreSQL is the online database. Supabase Auth manages user identities and sessions. The browser uses the project's publishable key with the signed-in session; the Flask server reads `SUPABASE_URL` and `SUPABASE_KEY` from environment variables.

**Never put a Supabase secret/service-role key in browser code or GitHub.** The server configuration for this project should use the publishable/anon key unless you have deliberately designed and secured a separate administrative workflow.

### 7.1 Database tables

| Table | Main columns | Purpose |
|---|---|---|
| `profiles` | `id`, `username`, `email`, `created_at` | Profile associated with a Supabase Auth user |
| `novels` | `id`, `user_id`, `title`, `genre`, `description`, `synopsis`, `status`, `created_at` | Books owned by users |
| `chapters` | `id`, `novel_id`, `chapter_number`, `title`, `content`, `created_at`, `updated_at` | Chapters belonging to a novel |
| `characters` | `id`, `novel_id`, `name`, `role`, `personality`, `background`, `created_at` | Character profiles belonging to a novel |
| `ai_history` | `id`, `user_id`, `novel_id`, `prompt`, `response`, `action_type`, `created_at` | Saved AI prompts and generated outputs |

### 7.2 Schema setup

The database schema is stored at `supabase/schema.sql`. It defines the tables, indexes, profile-creation trigger, chapter update timestamp trigger, grants, and RLS policies. If setting up a new Supabase project, review the SQL and run it in **Supabase Dashboard → SQL Editor**.

The schema enables RLS on all five tables. Policies restrict profiles and novels to their owner. Chapter and character policies verify ownership through the parent novel. AI-history policies restrict records to the authenticated user and check ownership of any linked novel.

### 7.3 Supabase verification checklist

In Supabase Dashboard → **Table Editor**, confirm that `profiles`, `novels`, `chapters`, `characters`, and `ai_history` exist. Create or update a test novel, chapter, character, and AI generation through the live application; refresh the tables and confirm that the records persist.

Run the following read-only checks in **SQL Editor** to inspect table existence and RLS configuration:

```sql
-- Check that the five expected public tables exist and RLS is enabled.
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
  and tablename in ('profiles', 'novels', 'chapters', 'characters', 'ai_history')
order by tablename;

-- Inspect the policies configured on those tables.
select tablename, policyname, cmd, roles
from pg_policies
where schemaname = 'public'
  and tablename in ('profiles', 'novels', 'chapters', 'characters', 'ai_history')
order by tablename, policyname;
```

**RLS test note:** SQL Editor runs with a privileged database role and is not a proof that an ordinary signed-in user is restricted. Verify user isolation through the application using two separate test accounts: Account B must not see or modify Account A's novels, chapters, characters, or AI history, and vice versa. Supabase explains that table owners and roles with `BYPASSRLS` are not subject to RLS policies: https://supabase.com/docs/guides/database/tables.

## 8. Authentication and Authorization

- Registration and login use Supabase Auth email/password methods.
- Signup metadata is used to populate the profile row through a database trigger.
- Authenticated pages check the current session and redirect unauthenticated visitors to login.
- RLS uses `auth.uid()` to restrict access to a user's own profile and novels.
- Chapter and character policies check ownership through the related novel.
- The AI-generation endpoint validates the supplied Supabase access token before calling Groq and saving AI history.

## 9. API Endpoints and Documentation

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Landing page |
| GET | `/signup` | Registration page |
| GET | `/login` | Login page |
| GET | `/reset-password` | Password update page |
| GET | `/dashboard` | Authenticated bookshelf |
| GET | `/editor?id=<novel_uuid>` | Writing desk for a selected novel |
| GET | `/characters` | Character Forge |
| GET | `/ai-studio` | AI Story Studio |
| GET | `/ai-history` | Saved AI history |
| GET | `/api/health` | Flask health check |
| GET | `/api/test-db` | Checks whether the backend can initialise the Supabase client |
| POST | `/api/ai/generate` | Validates the user, requests Groq generation, and saves AI history |

### AI generation request

Send a JSON body and include the signed-in user's Supabase access token in the `Authorization` header:

```http
POST /api/ai/generate
Content-Type: application/json
Authorization: Bearer <supabase_access_token>
```

```json
{
  "prompt": "Write an opening scene for a fantasy novel set in a floating city.",
  "action_type": "scene",
  "novel_id": "optional-novel-uuid"
}
```

A successful response includes `status`, `provider`, `model`, `generated_text`, and `history_saved`. The prompt can contain selected novel and character details assembled by the frontend. Do not place an API key in this request; the Groq key stays on the server.

## 10. AI Integration Details

- **Provider:** GroqCloud.
- **Model ID:** `openai/gpt-oss-20b` (configurable through `GROQ_MODEL`). This is the model identifier used with Groq's API; the application sends requests to Groq, not to the OpenAI API.
- **API style:** Groq Chat Completions API through the official Groq Python SDK.
- **Model documentation:** https://console.groq.com/docs/models
- **Quickstart:** https://console.groq.com/docs/quickstart
- **Rate limits:** https://console.groq.com/docs/rate-limits
- **Authentication:** the `GROQ_API_KEY` is stored only in the Flask server's `.env` file locally or in Render environment variables after deployment.
- **Free-tier note:** availability and request/token limits depend on the active Groq plan and model. Check the Groq console for the current limits; free usage is not unlimited.

## 11. Project Folder Structure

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
├── screenshots/
│   ├── 01-home.png
│   ├── 02-login.png
│   ├── 03-dashboard.png
│   ├── 04-writing-desk.png
│   ├── 05-character-forge.png
│   ├── 06-ai-studio.png
│   └── 07-ai-history.png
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

## 12. Installation and Setup Instructions

### Prerequisites

- Python 3.10 or newer
- Git
- A Supabase project
- A GroqCloud account and API key

### Run locally on Windows

1. Clone the repository and open the project folder (`NovelCraft_AI_Dreamlike`) in VS Code.
2. Create a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

4. Copy `.env.example` to `.env` and fill in your own credentials. Do not commit `.env`.
5. If using a new Supabase project, run `supabase/schema.sql` in Supabase SQL Editor.
6. Start Flask:

```powershell
python app.py
```

7. Open `http://127.0.0.1:5000`, register, and sign in. If email confirmation is enabled, complete the confirmation flow.
8. Create a novel before creating chapters or characters. Use Character Forge to save characters, then select them in AI Story Studio to add their details to the generation prompt.

If PowerShell blocks activation, run this once in the current terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 13. Environment Variables Configuration

| Variable | Required | Description |
|---|---|---|
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_KEY` | Yes | Supabase publishable/anon key used by the server-side Supabase client |
| `GROQ_API_KEY` | For AI features | Secret GroqCloud API key; server-side only |
| `GROQ_MODEL` | No | Groq model ID; defaults to `openai/gpt-oss-20b` |
| `FLASK_DEBUG` | No | Set to `false` in production |
| `PORT` | No | Port; defaults to `5000` locally and is supplied by Render when deployed |

Never commit `.env`, Groq API keys, database passwords, or Supabase secret/service-role keys. The `.gitignore` file should exclude `.env`, virtual environments, and Python cache folders.

## 14. Application Screenshots

The following images are stored in the repository's `screenshots/` folder. They should be captured from the running application.

### Home Page
![NovelCraft AI Home](screenshots/01-home.png)

### Login Page
![NovelCraft AI Login](screenshots/02-login.png)

### Dashboard
![NovelCraft AI Dashboard](screenshots/03-dashboard.png)

### Writing Desk
![NovelCraft AI Writing Desk](screenshots/04-writing-desk.png)

### Character Forge
![NovelCraft AI Character Forge](screenshots/05-character-forge.png)

### AI Story Studio
![NovelCraft AI Story Studio](screenshots/06-ai-studio.png)

### AI History
![NovelCraft AI History](screenshots/07-ai-history.png)

## 15. Deployment Details

The application is deployed as a Flask web service on Render. The production start command is:

```bash
gunicorn app:app --bind 0.0.0.0:$PORT
```

Set the required environment variables in Render's Environment settings (`SUPABASE_URL`, `SUPABASE_KEY`, `GROQ_API_KEY`, and `GROQ_MODEL`). Set `FLASK_DEBUG=false` in production. Do not upload a local `.env` file to Render or GitHub; enter secrets directly in Render's Environment settings.

**Live URL:** Add the exact public `https://...onrender.com` URL shown on the Render service overview page.  
After deployment, configure the same URL in Supabase Authentication → URL Configuration (Site URL and allowed redirect URLs), then test registration, login, password reset, CRUD, AI generation, AI History, and RLS using separate accounts.

## 16. Testing Checklist

- [ ] Register a test user and confirm the profile trigger creates a profile row.
- [ ] Sign in and sign out.
- [ ] Test password reset.
- [ ] Create a novel and verify it remains after refresh.
- [ ] Create and update chapters and verify persistence.
- [ ] Create, edit, and delete characters and verify persistence.
- [ ] Select saved characters in AI Studio and confirm their details influence the generated story.
- [ ] Generate AI content and confirm the AI-history row is saved.
- [ ] Verify RLS is enabled and policies exist on the five application tables.
- [ ] Use two separate test accounts to verify that neither can access the other's private records.
- [ ] Test the public Render deployment as well as localhost.
- [ ] Check the layout at desktop and mobile widths.

## 17. Future Enhancements

- Autosave and chapter version history.
- Rich-text editing and manuscript export to PDF/DOCX.
- Character relationship maps and richer world-building notes.
- AI suggestions based on selected manuscript text.
- Collaborative writing and team workspaces.

## 18. References and Documentation

- [Supabase Documentation](https://supabase.com/docs)
- [Supabase Auth](https://supabase.com/docs/guides/auth)
- [Supabase Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [Supabase Tables](https://supabase.com/docs/guides/database/tables)
- [Groq API Quickstart](https://console.groq.com/docs/quickstart)
- [Groq Supported Models](https://console.groq.com/docs/models)
- [Groq Rate Limits](https://console.groq.com/docs/rate-limits)
- [Groq Python SDK](https://github.com/groq/groq-python)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Render Documentation](https://render.com/docs)

---

**NovelCraft AI — Write the book only you can write.**
