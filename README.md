# Guided Lab: Support Ticket Agent with AWS Bedrock, LangChain and LangGraph

Build a stateful workflow that classifies a support ticket, routes it to a specialist, reviews the draft, and returns a final response.

**Live application:** [TicketFlow AI on Render](https://ticket-flow-9xpv.onrender.com/)

## Lab summary

| Item | Value |
|---|---|
| Level | Beginner to intermediate |
| Time | 90–120 minutes |
| Language | Python 3.11+ |
| Model provider | Amazon Bedrock |
| Suggested model | Amazon Nova Lite |
| AWS Region | `us-east-1` |
| Main libraries | LangChain, `langchain-aws`, LangGraph |

> Amazon Bedrock is pay-per-use. Set a budget, keep test prompts short, and avoid repeatedly running the full graph unnecessarily. Verify current pricing before starting.

## What each technology does

| Technology | Responsibility in this lab |
|---|---|
| Amazon Bedrock | Hosts and invokes the foundation model. |
| LangChain | Creates prompts, calls the model, and parses structured output. |
| LangGraph | Stores workflow state and controls branching and looping. |
| Boto3/AWS CLI | Supplies AWS authentication and direct Bedrock testing. |

## Deployed architecture

```mermaid
flowchart TD
    A["User browser"] -->|HTTPS| B["Render web service"]
    B --> C["Docker container"]
    C --> D["Uvicorn + FastAPI"]
    D --> E["LangGraph workflow"]
    E --> F["LangChain prompts"]
    F -->|API request| G["OpenRouter model"]
    G -->|Model response| F
    E -->|Final state| D
    D -->|JSON + static files| A
```

## AI workflow

```mermaid
flowchart TD
    A["Support ticket"] --> B["Classify"]
    B --> C{"Category"}
    C -->|Technical| D["Technical specialist"]
    C -->|Billing| E["Billing specialist"]
    C -->|General| F["General specialist"]
    D --> G["Review"]
    E --> G
    F --> G
    G -->|Approved| H["Final response"]
    G -->|Revise once| I["Revise response"]
    I --> G
```

## Delivery pipeline

```mermaid
flowchart LR
    A["Developer push"] --> B["GitHub repository"]
    B --> C["GitHub Actions CI"]
    C --> D["Syntax check + pytest"]
    D --> E["Docker image build"]
    E --> F["Render deployment"]
    F --> G["Live TicketFlow service"]
```

## Project structure

```text
aws-langchain-langgraph-lab/
├── .env.example
├── iam-policy.json
├── requirements.txt
├── test_bedrock.py
├── src/
│   └── app.py
└── tests/
    └── test_routing.py
```

---

## Step 0: Set a cost alert

In AWS Console, open **Billing and Cost Management → Budgets → Create budget**. Create a small monthly cost budget and add your email address.

A budget sends alerts; it does not automatically stop Bedrock usage.

---

## Step 1: Confirm Bedrock access

1. Sign in to AWS Console.
2. Change the Region to **US East (N. Virginia) `us-east-1`**.
3. Search for **Amazon Bedrock**.
4. Open **Model catalog**.
5. Search for **Amazon Nova Lite**.
6. Open the model and confirm that it can be used in the playground.

AWS enables access to most Bedrock foundation models by default when the account has the required AWS Marketplace permissions. Amazon models avoid the first-time use-case form required by Anthropic.

### Record the model ID

This lab defaults to:

```text
amazon.nova-lite-v1:0
```

Model availability and inference requirements can change by Region. If the console provides a different model or inference profile ID, store it later in `BEDROCK_MODEL_ID` without changing the Python code.

---

## Step 2: Configure least-privilege IAM access

The included `iam-policy.json` permits listing foundation models and invoking Bedrock models. For a personal learning account, attach the policy to the IAM identity used by your AWS CLI.

Do not create or share long-term root-user access keys. Prefer an IAM user for a learning account, IAM Identity Center, AWS CloudShell, or temporary credentials.

### Verify your current identity

```bash
aws sts get-caller-identity
```

Expected result: JSON containing your account, ARN, and user or role ID.

### Confirm the Region

```bash
aws configure get region
```

If blank or different:

```bash
aws configure set region us-east-1
```

### Confirm Bedrock can be reached

```bash
aws bedrock list-foundation-models --region us-east-1 --output table
```

If access is denied, attach the lab IAM policy or ask the account administrator for Bedrock invoke permissions.

---

## Step 3: Create the Python environment

Open the project folder in VS Code, then open its terminal.

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use Command Prompt instead of weakening the computer's execution policy.

### Windows Command Prompt

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Copy `.env.example` to `.env`. The defaults are already suitable if Nova Lite is available in `us-east-1`.

Never put AWS access keys in `.env` for this lab. Boto3 automatically uses the credentials configured for the AWS CLI.

---

## Step 4: Test Bedrock without LangChain

Run:

```bash
python test_bedrock.py
```

Expected output resembles:

```text
Bedrock connection successful.
Response: Connection confirmed.
```

This isolates AWS access from LangChain and LangGraph. If it fails, fix Bedrock authentication or model access before moving forward.

### Common errors

| Error | Meaning | Fix |
|---|---|---|
| `NoCredentialsError` | Boto3 cannot find AWS credentials. | Configure AWS CLI and rerun `aws sts get-caller-identity`. |
| `AccessDeniedException` | The identity cannot invoke the model. | Attach the included IAM policy at the correct IAM identity. |
| `ResourceNotFoundException` | The model ID is unavailable in the selected Region. | Check Bedrock Model catalog and update `BEDROCK_MODEL_ID`. |
| Inference profile required | Direct model invocation is not supported for that selection. | Copy the compatible inference profile ID from Bedrock and use it as `BEDROCK_MODEL_ID`. |
| `ValidationException` | The model or request parameters are incompatible. | Confirm the model supports the Bedrock Converse API. |

---

## Step 5: Understand the graph state

Open `src/app.py` and find `TicketState`.

```python
class TicketState(TypedDict):
    ticket: str
    category: str
    urgency: str
    summary: str
    draft_response: str
    review_feedback: str
    approved: bool
    revision_count: int
    final_response: str
```

State is the shared record carried through the graph. Each node reads the fields it needs and returns only the fields it updates.

For example, the classifier receives `ticket` and returns `category`, `urgency`, and `summary`.

---

## Step 6: Identify the LangChain components

The lab creates the Bedrock chat model with:

```python
llm = ChatBedrockConverse(
    model_id=MODEL_ID,
    region_name=AWS_REGION,
    temperature=0,
    max_tokens=350,
)
```

The classifier uses a prompt, model, and structured output schema:

```python
classifier = classification_prompt | llm.with_structured_output(TicketClassification)
```

The pipe operator creates a chain:

```text
Prompt → Bedrock model → validated Pydantic object
```

This is the LangChain part of the project.

---

## Step 7: Identify the LangGraph components

The graph is assembled using:

```python
builder = StateGraph(TicketState)
```

Nodes are Python functions:

```python
builder.add_node("classify", classify_ticket)
builder.add_node("technical", technical_specialist)
builder.add_node("billing", billing_specialist)
builder.add_node("general", general_specialist)
builder.add_node("review", review_response)
builder.add_node("revise", revise_response)
builder.add_node("finalize", finalize_response)
```

Conditional edges make decisions:

```python
builder.add_conditional_edges(
    "classify",
    route_by_category,
    {
        "technical": "technical",
        "billing": "billing",
        "general": "general",
    },
)
```

This is the LangGraph part of the project.

---

## Step 8: Run the completed workflow

Run interactively:

```bash
python src/app.py
```

Example ticket:

```text
I was charged twice for my monthly subscription. Please help me correct the duplicate charge.
```

The final output includes:

- classification;
- urgency;
- ticket summary;
- number of revisions;
- final response.

The program prints each graph update so you can see the path taken.

---

## Step 9: Test all three routes

### Technical

```text
The application returns a 500 error whenever I upload a CSV file.
```

### Billing

```text
My card was charged twice for the same subscription renewal.
```

### General

```text
Where can I find your documentation and normal support hours?
```

For every run, confirm that the classifier chooses the expected specialist node.

---

## Step 10: Run local tests

```bash
pytest -q
```

These tests validate deterministic routing functions without invoking Bedrock, so they do not incur model charges.

---

## Step 11: Learning challenges

Complete these in order:

1. Add an `account` category and specialist node.
2. Add a `customer_name` field to the state and personalize the final response.
3. Change the maximum revision count from one to two.
4. Log the graph path to a list stored in state.
5. Add a human approval step using LangGraph interrupts.
6. Add a SQLite checkpointer so a thread can resume after the program stops.
7. Create a Streamlit interface only after the terminal workflow is stable.

---

## Knowledge check

1. What job does Amazon Bedrock perform?
2. What is a LangChain chain?
3. Why use structured output for classification?
4. What information is stored in `TicketState`?
5. What is the difference between a node and an edge?
6. Why is category routing deterministic after classification?
7. Why is the revision loop limited?
8. Which tests can run without calling Bedrock?
9. Why should AWS credentials not be hard-coded?
10. When would a workflow be preferable to a fully autonomous agent?

---

## Cost and cleanup

The local Python files and LangGraph itself do not create persistent AWS infrastructure. Bedrock charges for model inference according to input and output usage.

After the lab:

1. Stop running the program.
2. Review **Billing and Cost Management → Cost Explorer** when cost data becomes available.
3. Keep the budget alert active.
4. Remove the custom IAM policy if it was created only for this lab.
5. Delete any long-term access key that was created solely for temporary lab use; prefer temporary credentials for future work.

There is no EC2 instance, database, Lambda function, or Bedrock provisioned throughput to delete in this version.

## Official references

- [Amazon Bedrock API Python examples](https://docs.aws.amazon.com/bedrock/latest/userguide/getting-started-api-ex-python.html)
- [Amazon Bedrock model access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
