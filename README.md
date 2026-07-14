# TicketFlow AI

TicketFlow AI is a full-stack support-ticket processing application built with FastAPI, LangChain, LangGraph, OpenRouter, and Docker.

The application receives a support request, uses an AI workflow to classify and process it, and returns a structured response through a modern web interface.

Live application: https://ticket-flow-9xpv.onrender.com/

## Features

* Modern browser-based interface
* FastAPI backend
* LangGraph workflow orchestration
* LangChain model integration
* OpenRouter for AI model access
* Automated ticket classification and routing
* Docker container support
* API documentation through Swagger UI
* Automated testing with Pytest
* GitHub Actions CI pipeline
* Deployment on Render

## Technology Stack

| Component      | Technology               | Engineering role                                    |
| -------------- | ------------------------ | --------------------------------------------------- |
| Frontend       | HTML, CSS and JavaScript | Collects user input and displays results            |
| API            | FastAPI                  | Exposes the application through HTTP endpoints      |
| Server         | Uvicorn                  | Runs the FastAPI application                        |
| AI integration | LangChain                | Connects prompts and application logic to the model |
| Workflow       | LangGraph                | Controls ticket-processing steps and routing        |
| Model provider | OpenRouter               | Provides access to the selected language model      |
| Validation     | Pydantic                 | Validates incoming and outgoing API data            |
| Testing        | Pytest                   | Verifies the routing and application logic          |
| Container      | Docker                   | Packages the application and its dependencies       |
| CI             | GitHub Actions           | Tests and builds the project automatically          |
| Hosting        | Render                   | Runs the deployed Docker application                |

## Architecture

```mermaid
flowchart TD
    A["User browser"] -->|HTTPS| B["Render web service"]
    B --> C["Docker container"]
    C --> D["Uvicorn server"]
    D --> E["FastAPI application"]
    E --> F["LangGraph workflow"]
    F --> G["LangChain prompts"]
    G -->|API request| H["OpenRouter model"]
    H -->|Model response| G
    F -->|Processed ticket| E
    E -->|JSON response| A
```

## How the Application Works

1. The user enters a support ticket in the frontend.
2. JavaScript sends the ticket to the FastAPI backend.
3. FastAPI validates the request.
4. The backend creates the initial LangGraph state.
5. LangGraph moves the ticket through the required processing nodes.
6. LangChain sends the appropriate prompt to OpenRouter.
7. The selected model analyzes the ticket.
8. LangGraph applies routing decisions based on the model result.
9. FastAPI returns the final structured response.
10. The frontend displays the result to the user.

## Project Structure

```text
ticketflow-ai/
├── src/
│   ├── app.py
│   └── api.py
├── static/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
│   └── test_routing.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

Your filenames may be slightly different depending on how the frontend is organized.

## Main Application Components

### `src/app.py`

This file contains the AI workflow.

Its responsibilities include:

* Loading the OpenRouter configuration
* Defining the ticket state
* Creating LangChain prompts
* Defining LangGraph nodes
* Deciding how tickets should be routed
* Building and compiling the graph
* Creating the initial state for each ticket

### `src/api.py`

This file exposes the application as a web API.

Its responsibilities include:

* Creating the FastAPI application
* Defining request and response models
* Receiving tickets from the frontend or Postman
* Calling the LangGraph workflow
* Returning results as JSON
* Serving frontend files if configured to do so

### Frontend files

The frontend provides the visual interface.

* `index.html` defines the page structure.
* `styles.css` controls the appearance and responsive layout.
* `app.js` sends requests to FastAPI and displays the response.

### `tests/test_routing.py`

This file tests application logic without requiring a real OpenRouter request.

Typical tests verify:

* Initial state creation
* Category-based routing
* Review routing
* Expected workflow decisions

### `Dockerfile`

The Dockerfile describes how to package and run the application.

It normally:

1. Starts with a Python base image.
2. Creates an application directory.
3. copies the requirements file.
4. Installs Python dependencies.
5. Copies the project code.
6. Starts Uvicorn.

### `docker-compose.yml`

Docker Compose provides a convenient command for building and running the container locally. It can also pass environment variables from your local `.env` file into the container.

## Requirements

Install the following software:

* Python 3.12 or a compatible Python version
* Git
* Docker Desktop, if you want to run the container
* An OpenRouter account and API key

## OpenRouter Configuration

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your-openrouter-api-key
OPENROUTER_MODEL_ID=openai/gpt-4o-mini
```

Replace the example model ID with the OpenRouter model used by your application.

Do not commit the `.env` file or expose the real API key in GitHub, frontend code, screenshots, or logs.

The frontend must never contain `OPENROUTER_API_KEY`. Only the backend should communicate with OpenRouter.

## Local Installation

Clone the repository and enter the project directory:

```bash
git clone YOUR_REPOSITORY_URL
cd YOUR_REPOSITORY_NAME
```

Create a virtual environment:

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the `.env` file and add your OpenRouter configuration.

## Run the Application Locally

Run Uvicorn from the project root:

```bash
python -m uvicorn src.api:app --reload
```

Open the application:

```text
http://127.0.0.1:8000
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Running the command from the project root is important because Python must be able to locate the `src` package.

## Test the API with Postman

Postman can test the backend independently from the frontend.

1. Start the FastAPI application.
2. Open Postman.
3. Create a `POST` request.
4. Enter the API endpoint used by your project, for example:

```text
http://127.0.0.1:8000/tickets
```

5. Open **Body**.
6. Select **raw** and **JSON**.
7. Enter a request matching the API model, for example:

```json
{
  "message": "I cannot sign in to my account"
}
```

8. Select **Send**.

The exact endpoint and JSON field names must match those defined in `src/api.py`.

Postman is useful for checking:

* Whether the backend is running
* Whether an endpoint accepts the expected data
* Whether validation is working
* Which HTTP status code is returned
* Whether the AI workflow returns valid JSON

Postman does not monitor the entire application. It primarily tests and observes HTTP APIs.

## Run the Tests

Run:

```bash
pytest -q
```

Tests should not require a real OpenRouter API call. If the application checks environment variables during import, the test workflow can use safe placeholders:

```yaml
env:
  OPENROUTER_API_KEY: test-placeholder
  OPENROUTER_MODEL_ID: openai/gpt-4o-mini
```

A better long-term design is to validate the real API key only when the model is actually called, rather than when `src/app.py` is imported.

## Run with Docker

Make sure Docker Desktop is open and its Linux container engine is running.

Build the image:

```bash
docker build -t ticketflow-ai .
```

Run the container:

```bash
docker run --rm -p 8000:8000 --env-file .env ticketflow-ai
```

Then open:

```text
http://localhost:8000
```

If the project includes Docker Compose, run:

```bash
docker compose up --build
```

Stop it with:

```bash
docker compose down
```

## Uvicorn and Docker

Uvicorn and Docker have different responsibilities:

* Uvicorn is the web server that runs FastAPI.
* Docker packages Uvicorn, FastAPI, the application code, and their dependencies into a portable container.
* Render runs the packaged application on its hosting infrastructure.

Docker does not replace Uvicorn. The container still needs a server process such as Uvicorn to accept web requests.

## Continuous Integration

The GitHub Actions workflow runs when code is pushed to `main` or when a pull request targets `main`.

The pipeline:

1. Downloads the repository.
2. Sets up Python.
3. Installs dependencies.
4. Checks Python syntax.
5. Runs the tests.
6. Builds the Docker image.

Example workflow:

```yaml
name: TicketFlow CI

on:
  push:
    branches: ["main"]
  pull_request:
    branches: ["main"]

jobs:
  test-and-build:
    runs-on: ubuntu-latest

    steps:
      - name: Download repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Check Python syntax
        run: python -m py_compile src/app.py src/api.py

      - name: Run tests
        env:
          OPENROUTER_API_KEY: test-placeholder
          OPENROUTER_MODEL_ID: openai/gpt-4o-mini
        run: pytest -q

      - name: Build Docker image
        run: docker build -t ticketflow-ai:${{ github.sha }} .
```

The placeholder key is used only to allow isolated tests to load the configuration. It must not be used for real model requests.

## Deployment on Render

The project is deployed at:

https://ticket-flow-9xpv.onrender.com/

Render runs the application as a web service.

The deployment environment requires these secret environment variables:

```text
OPENROUTER_API_KEY
OPENROUTER_MODEL_ID
```

Set their real values in the Render dashboard. Do not place the real values in the repository.

The application must listen on Render’s assigned port. A typical start command is:

```bash
uvicorn src.api:app --host 0.0.0.0 --port $PORT
```

If the Dockerfile already contains the correct startup command, Render can start the container using that configuration.

## API Security

* Keep the OpenRouter API key on the backend.
* Never place secrets in JavaScript or HTML.
* Never commit `.env`.
* Use Render environment variables for production secrets.
* Avoid logging API keys.
* Validate all incoming API data.
* Restrict allowed frontend origins when configuring CORS.
* Add authentication and rate limiting before using the application for sensitive or public production workloads.

## Current Deployment Model

This project currently uses:

```text
Browser → Render → Docker → Uvicorn → FastAPI
        → LangGraph → LangChain → OpenRouter
```

It does not require AWS services or AWS environment variables.

## Learning Outcomes

This project demonstrates how to:

* Build a Python API with FastAPI
* Serve a frontend from a backend application
* Connect an application to an AI model through OpenRouter
* Create multi-step workflows with LangGraph
* Use LangChain for model communication
* Validate data with Pydantic
* Test routing logic with Pytest
* Package an application with Docker
* Create a CI pipeline with GitHub Actions
* Deploy a full-stack containerized application on Render

## Future Improvements

Possible improvements include:

* User authentication
* Persistent ticket storage
* Ticket history
* Request rate limiting
* Structured application logging
* Health and readiness endpoints
* Improved error handling
* Additional automated tests
* Model fallback support
* Human approval steps
* Monitoring and alerting
* A custom domain

## License

This project is intended for learning and portfolio demonstration.
