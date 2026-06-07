# Shared Electric Vehicle Management System (SEVMS)

A comprehensive software system for managing shared electric vehicles in a city environment.

## Project Structure

```
swi/
├── docs/                    # Documentation
│   ├── requirements.md      # Requirements engineering
│   ├── architecture.md      # Software architecture
│   ├── testing_plan.md      # Testing plan
│   └── evolution.md         # Software evolution
├── src/                     # Source code
│   ├── models/              # Domain models
│   ├── services/            # Business logic services
│   ├── api/                 # REST API layer
│   └── main.py              # Console application entry point
├── tests/                   # Test suite
├── requirements.txt         # Python dependencies
└── README.md
```

## Running the Application

### Console Application
```bash
pip install -r requirements.txt
python src/main.py
```

### REST API
```bash
python src/api/server.py
```

### Tests
```bash
pytest tests/ -v
```

## Sample API Calls

See `docs/architecture.md` for curl examples.
