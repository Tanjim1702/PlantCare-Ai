# Plant Disease Diagnosis Expert System
## Project Documentation

**Project Type:** Rule-Based Artificial Intelligence Expert System  
**Programming Language:** Python  
**Frontend Framework:** Streamlit  
**Knowledge Base:** JSON  
**Database:** SQLite  

---

# 1. Introduction

The Plant Disease Diagnosis Expert System is a rule-based artificial intelligence application designed to help users identify possible plant diseases based on observable symptoms.

The system collects information about plant symptoms, such as leaf curling, yellowing, spots, wilting, and stem discoloration. It then applies predefined IF–THEN rules to analyze the collected information and generate possible diagnoses.

The project uses two artificial intelligence reasoning techniques:

- Forward Chaining
- Backward Chaining

The system also provides explanations for its diagnostic results, allowing users to understand which symptoms and rules contributed to a possible diagnosis.

This application is developed as an educational decision-support system. It does not replace laboratory testing or professional agricultural advice.

# 2. Project Objectives

The main objectives are:

1. Develop a rule-based expert system for plant disease diagnosis.
2. Collect plant symptoms through an interactive user interface.
3. Implement Forward Chaining and Backward Chaining.
4. Store disease information and diagnostic rules separately from the application logic.
5. Provide understandable explanations for diagnostic results.
6. Maintain a history of previous consultations using SQLite.
7. Demonstrate how artificial intelligence reasoning techniques can solve a practical problem.

# 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Interactive web interface |
| JSON | Store diseases, facts, rules, and references |
| SQLite | Store diagnosis history |
| HTML/CSS | Presentation and styling through the application |
| GitHub | Project source-code management |

# 4. System Architecture

The system consists of several major components.

## 4.1 User Interface

The Streamlit interface allows users to:
- Navigate through different application pages.
- Start a new diagnosis.
- Answer questions about plant symptoms.
- View possible disease diagnoses.
- Review diagnostic history.
- Explore the knowledge base.

## 4.2 Knowledge Base

The knowledge base stores the expert knowledge required for diagnosis.

It includes:

- Disease descriptions.
- Observable symptoms.
- Derived facts.
- IF–THEN rules.
- Disease references and sources.

The knowledge base is stored in JSON files, making it easier to update disease information and rules.

## 4.3 Inference Engine

The inference engine is responsible for applying logical reasoning to the available facts.

It implements two reasoning techniques:

**Forward Chaining:** Starts with known facts and applies rules to generate new facts until no more rules can be activated.

**Backward Chaining:** Starts with a target conclusion and checks whether the required conditions can be established using existing facts and rules.

## 4.4 Working Memory

Working Memory stores information during a diagnosis.

It contains:
- Facts provided by the user.
- Facts inferred by the inference engine.
- Information about which rules produced inferred facts.

## 4.5 Explanation Module

The explanation module helps users understand the diagnostic result by showing supporting evidence and the reasoning behind the system's conclusions.

## 4.6 Database

SQLite is used to maintain the history of previous consultations.

# 5. Project Folder Structure

The main project structure is:

```text
Plant-Disease-Expert-System/
│
├── app.py
│
├── pages/
│   ├── dashboard.py
│   ├── diagnosis.py
│   ├── results.py
│   ├── history.py
│   ├── knowledge_base.py
│   └── how_it_works.py
│
├── plant_expert/
│   ├── engine.py
│   ├── kb_loader.py
│   ├── consultation.py
│   ├── explain.py
│   ├── storage.py
│   ├── ui.py
│   │
│   └── data/
│       ├── diseases.json
│       ├── facts.json
│       ├── rules.json
│       └── sources.json
│
├── assets/
│   └── style.css
│
├── docs/
│
├── requirements.txt
└── README.md
```

## 5.1 Important Files

| File | Description |
|---|---|
| `app.py` | Main application entry point |
| `engine.py` | Implements Forward and Backward Chaining |
| `kb_loader.py` | Loads and validates knowledge-base data |
| `consultation.py` | Coordinates the diagnosis process |
| `explain.py` | Generates reasoning explanations |
| `storage.py` | Manages SQLite diagnosis history |
| `diseases.json` | Contains disease information |
| `facts.json` | Contains observable and derived facts |
| `rules.json` | Contains IF–THEN diagnostic rules |
| `sources.json` | Contains disease knowledge references |
| `style.css` | Contains application styling |

# 6. Disease Coverage

The current knowledge base contains eight disease or disorder entries.

| Category | Number | Examples |
|---|---:|---|
| Fungal | 3 | Early Blight, Septoria Leaf Spot, Fusarium Wilt |
| Bacterial | 2 | Bacterial Spot, Bacterial Wilt |
| Oomycete | 1 | Late Blight |
| Viral | 1 | Tomato Yellow Leaf Curl Disease |
| Physiological disorder | 1 | Blossom End Rot |
| **Total** | **8** | |

The knowledge base contains 45 diagnostic rules and 31 observable facts.

Note: Blossom End Rot is a physiological disorder, not an infectious disease.

# 7. Artificial Intelligence Reasoning Techniques

## 7.1 Forward Chaining

Forward Chaining is a data-driven reasoning technique.

It starts with the facts provided by the user and checks whether the conditions of any rules are satisfied.

The process is:

1. Collect initial facts from the user.
2. Store the facts in Working Memory.
3. Check the available IF–THEN rules.
4. Find rules whose conditions are satisfied.
5. Fire applicable rules and generate new facts.
6. Repeat the process until no more rules can fire.
7. Present the possible diagnosis.

**Example:**

```text
IF leaves curl upward/inward
AND young leaves show interveinal yellowing
THEN suspect Tomato Yellow Leaf Curl Disease.
```

If the conditions are satisfied, the system infers the new fact that TYLCV is suspected.

The process continues with other rules to determine whether there is sufficient evidence for a likely diagnosis.

**Implementation:** `plant_expert/engine.py`

Main function: `forward_chain()`

## 7.2 Backward Chaining

Backward Chaining is a goal-driven reasoning technique.

Instead of starting with symptoms, it starts with a target conclusion and works backward to determine whether that conclusion can be established.

The process is:

1. Select a diagnostic goal.
2. Find rules that can establish the goal.
3. Examine the conditions of those rules.
4. Check known facts or recursively investigate derived facts.
5. Ask the user about missing observable information when necessary.
6. Determine whether the goal is supported, disproved, or remains unknown.

**Example:**

```text
GOAL:
Diagnose Tomato Yellow Leaf Curl Disease.

Required evidence:
- Suspected TYLCV
- Flower drop

To establish suspected TYLCV:
- Upward/inward leaf curling
- Interveinal yellowing of young leaves
```

If the required conditions are established, the system can support the diagnostic goal.

**Implementation:** `plant_expert/engine.py`

Main class: `BackwardSession`

Main method: `prove()`

## 7.3 Difference Between Both Techniques

| Forward Chaining | Backward Chaining |
|---|---|
| Data-driven | Goal-driven |
| Starts with known facts | Starts with a target goal |
| Applies rules to infer conclusions | Finds rules that support a conclusion |
| Moves from facts to conclusions | Moves from conclusions to required facts |

# 8. Knowledge Base and IF–THEN Rules

The system uses a structured knowledge base containing facts and diagnostic rules.

A rule consists of:

- Rule ID
- Premises (conditions)
- Conclusion
- Priority
- Supporting sources
- Additional explanation

Example:

```json
{
  "id": "R40",
  "premises": [
    "leaves_curl_upward_inward",
    "young_leaves_interveinal_yellowing"
  ],
  "conclusion": "suspect_tomato_yellow_leaf_curl"
}
```

This example represents a rule that identifies a suspicion of Tomato Yellow Leaf Curl Disease when both specified symptoms are present.

# 9. Diagnostic Workflow

The general diagnostic workflow is:

1. The user opens the application.
2. The user starts a new consultation.
3. The system collects symptom information.
4. User answers are stored as initial facts.
5. The inference engine evaluates diagnostic rules.
6. New facts are generated when rule conditions are satisfied.
7. The explanation module prepares the reasoning information.
8. The application displays possible diagnoses and supporting evidence.
9. The consultation can be stored in the diagnosis history.

The system supports three types of symptom responses:

- **Yes:** The symptom is observed.
- **No:** The symptom is checked and confirmed absent.
- **Unknown:** The user cannot determine whether the symptom is present.

Unknown information is not automatically treated as a negative answer.

# 10. Example Diagnostic Demonstration

Consider a tomato plant showing the following symptoms:

| Symptom | Observation |
|---|---|
| Upward/inward leaf curling | Yes |
| Young leaf interveinal yellowing | Yes |
| Small and crumpled leaves | Yes |
| Stunted plant growth | Yes |
| Shortened internodes | Yes |
| Whiteflies observed | Unknown |
| Flower drop | Yes |

The system uses the available observations to evaluate the TYLCV diagnostic rules.

An example reasoning path is:

```text
R40:
Leaf curling + young leaf yellowing
        ↓
Suspect TYLCV

R42:
Suspect TYLCV + stunted plant
+ shortened internodes
        ↓
Support TYLCV

R44:
Support TYLCV + flower drop
        ↓
Likely TYLCV diagnosis

R45:
TYLCV diagnosis
        ↓
Recommend confirmation
```

The result is a possible match, not a guaranteed diagnosis.

# 11. Application Features

The application includes the following main sections:

### Dashboard
Provides an overview of the system and access to its main features.

### Diagnosis
Allows users to enter observations and answer symptom-related questions.

### Results
Displays possible diagnoses and the evidence supporting them.

### History
Provides access to previously saved consultations.

### Knowledge Base
Allows users to explore disease information and diagnostic knowledge.

### How It Works
Explains the reasoning process and the underlying expert-system concepts.

# 12. Installation and Execution

## Requirements

- Python 3.10 or later, subject to compatibility with the installed dependencies.
- pip package manager.
- Required Python libraries.

## Step 1: Download the Project

Download or clone the project repository from GitHub.

## Step 2: Open the Project Folder

Open a terminal or Command Prompt inside the project directory.

## Step 3: Install Dependencies

Run:

```bash
py -m pip install -r requirements.txt
```

## Step 4: Run the Application

Execute:

```bash
py -m streamlit run app.py
```

## Step 5: Open the Application

Streamlit will provide a local address, normally:

```text
http://localhost:8501
```

Open this address in a web browser.

# 13. Testing and Validation

The system should be evaluated using different diagnostic scenarios.

Recommended test cases include:

1. Positive scenario: Required symptoms are present.
2. Negative scenario: Important rule conditions are contradicted.
3. Incomplete scenario: Some symptoms are unknown.
4. Conflicting scenario: Evidence supports more than one possible condition.
5. Backward Chaining scenario: A diagnostic goal is investigated using required facts.

The inference engine and knowledge-base loading can be tested independently of the Streamlit interface.

Testing should verify:
- Correct rule activation.
- Correct inferred facts.
- Appropriate handling of unknown information.
- Correct reasoning explanations.
- Proper storage and retrieval of consultation history.

# 14. Limitations

Although the system provides useful educational diagnostic support, it has several limitations:

1. The system depends on the accuracy of its predefined rules.
2. It relies on user-provided symptom observations.
3. Different diseases may have similar symptoms.
4. It does not perform image-based plant disease recognition.
5. It does not connect to live weather or environmental sensors.
6. Its knowledge base covers only a limited number of plant diseases and disorders.
7. Its results are possible matches and should not be considered confirmed diagnoses.

Professional agricultural advice and laboratory testing may be necessary to confirm a disease.

# 15. Future Improvements

Possible future developments include:

- Expanding the knowledge base with more plant diseases.
- Adding more crops and observable symptoms.
- Improving diagnostic explanations.
- Adding additional test scenarios and evaluation metrics.
- Introducing image-based disease recognition as a separate feature.
- Integrating environmental information from reliable sources.
- Improving the user interface and reporting features.

# 16. Conclusion

The Plant Disease Diagnosis Expert System demonstrates how artificial intelligence and knowledge-based reasoning can be applied to plant disease diagnosis.

By combining a structured knowledge base, IF–THEN rules, Forward Chaining, and Backward Chaining, the system can analyze observable symptoms and identify possible plant diseases.

The project also demonstrates important expert-system concepts such as Working Memory, inference engines, knowledge representation, and explanation facilities.

Overall, it serves as an educational prototype showing how rule-based artificial intelligence can support preliminary plant disease identification.
