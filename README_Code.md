# Phishing & Spam Detection Web Application

## Overview
This project is a full-stack web application for detecting suspicious messages, including **spam**, **phishing**, and **account takeover style attacks**. Users can paste an email, SMS, or direct message into the interface, submit it for analysis, and receive a prediction with a risk label, confidence score, explanation, recent check history, and live visualizations.

The system combines:
- a **React + Vite frontend** for the user interface,
- a **FastAPI backend** for API handling,
- a **hybrid detection pipeline** that uses a trained machine learning model plus phishing-specific heuristics,
- and multiple datasets merged to support message examples and analysis.

## Main Features
- Analyze suspicious messages through a web interface
- Return a prediction as **safe** or **spam**
- Provide richer labels such as:
  - **Normal / Low Risk**
  - **Suspicious Spam / Medium Risk**
  - **Phishing / Account Scam Risk**
  - **Gibberish / Suspicious Content**
- Show explanation reasons for each prediction
- Load random **spam**, **safe**, or **phishing-like** examples from merged datasets
- Display live charts for dataset distribution and prediction confidence
- Support responsive layout for desktop, tablet, and mobile
- Support dark mode

## Technology Stack
### Frontend
- React
- Vite
- Tailwind CSS
- Chart.js
- react-chartjs-2
- lucide-react

### Backend
- Python
- FastAPI
- Uvicorn
- scikit-learn
- pandas

### Machine Learning / Detection
- TF-IDF vectorization
- Trained pickle model (`spam_model.pkl`)
- Saved vectorizer (`vectorizer.pkl`)
- Rule-based phishing scoring using `detector_config.json`
- Additional heuristic checks for gibberish, nonsense words, obfuscation, and punctuation anomalies

## Project Structure
A recommended project structure is shown below:

```text
project-root/
├── backend/
│   ├── main.py
│   └── predictor.py
├── ml/
│   ├── dataset.csv
│   ├── phishing_email.csv
│   ├── spam.csv
│   ├── Youtube-Spam-Dataset.csv
│   ├── detector_config.json
│   ├── spam_detection.py
│   └── models/
│       ├── spam_model.pkl
│       └── vectorizer.pkl
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── main.jsx
│   │   └── components/
│   │       ├── HeroSection.jsx
│   │       ├── MessageForm.jsx
│   │       ├── NavBar.jsx
│   │       ├── RecentChecks.jsx
│   │       ├── ResultCard.jsx
│   │       ├── SafetyTips.jsx
│   │       └── VisualizationSection.jsx
│   ├── package.json
│   └── vite.config.js
└── README.md
```

> Note: Your actual folders can differ slightly, but the backend expects the model and dataset files to be discoverable through the paths used in `predictor.py`.

## Prerequisites
Install the following before running the project:
- **Python 3.10+** recommended
- **Node.js 18+** recommended
- **npm**

## Backend Setup
### 1. Open the backend directory
```bash
cd backend
```

### 2. Create and activate a virtual environment
#### Windows
```bash
python -m venv .venv
.venv\Scripts\activate
```

#### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install backend dependencies
```bash
pip install -r requirements.txt
```

If you do not have a `requirements.txt` inside the backend folder, install the required packages manually:

```bash
pip install fastapi "uvicorn[standard]" scikit-learn pandas
```

### 4. Make sure the ML assets are available
The backend requires the following files:
- `spam_model.pkl`
- `vectorizer.pkl`
- `dataset.csv`
- `phishing_email.csv`
- `spam.csv`
- `Youtube-Spam-Dataset.csv`
- `detector_config.json`

Recommended locations:
- `ml/models/` for `spam_model.pkl` and `vectorizer.pkl`
- `ml/` for the CSV files and `detector_config.json`

### 5. Run the backend server
From the project root:

```bash
uvicorn backend.main:app --reload
```

If you are already inside the `backend` folder, use:

```bash
uvicorn main:app --reload
```

### 6. Confirm the backend is running
Open these in your browser:
- Root: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/api/health`
- Swagger docs: `http://127.0.0.1:8000/docs`

## Frontend Setup
### 1. Open the frontend directory
```bash
cd frontend
```

### 2. Install frontend dependencies
If `package.json` already exists:

```bash
npm install
```

If you need to install the main dependencies manually, they should include:

```bash
npm install react react-dom lucide-react chart.js react-chartjs-2
npm install -D vite tailwindcss
```

### 3. Start the frontend
```bash
npm run dev
```

Vite will usually start on:
- `http://localhost:5173`

## Connecting Frontend and Backend
The frontend calls the backend using routes such as:
- `POST /api/analyze`
- `GET /api/example/{example_type}`

The backend already allows local frontend origins including:
- `http://localhost:5173`
- `http://127.0.0.1:5173`
- `http://localhost:3000`
- `http://127.0.0.1:3000`
- `http://localhost:4173`
- `http://127.0.0.1:4173`

If the frontend and backend are running separately and requests fail, make sure you either:
- configure a Vite proxy, or
- use the full backend URL in your fetch requests.

A simple Vite proxy example:

```js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000'
    }
  }
})
```

## How to Use the Application
1. Start the backend.
2. Start the frontend.
3. Open the frontend in your browser.
4. Paste a suspicious email, SMS, or message into the text area.
5. Click **Analyze message**.
6. Review the result card:
   - prediction,
   - label,
   - confidence,
   - explanation reasons.
7. Check the visualizations for:
   - ham vs spam counts,
   - class percentages,
   - current prediction confidence.
8. Use **Load spam example** or **Load safe example** to test example messages.
9. Use **Clear** to reset the form.
10. Switch between light and dark mode if needed.

## API Endpoints
### `GET /`
Returns a simple message showing that the backend API is running.

### `GET /api/health`
Checks backend health and whether the predictor loaded successfully.

### `POST /api/analyze`
Analyzes a user message.

Example request:

```json
{
  "message": "Urgent: Your PayPal account has been suspended. Verify your password now."
}
```

Example response:

```json
{
  "prediction": "spam",
  "label": "Phishing / Account Scam Risk",
  "confidence": "91.50",
  "reasons": [
    "The message contains a link or link-like pattern often used in phishing.",
    "The text asks for login details, password, OTP, PIN, or similar credentials."
  ],
  "dataset_stats": {
    "total_messages": 10000,
    "ham_count": 7000,
    "spam_count": 3000,
    "ham_percentage": 70.0,
    "spam_percentage": 30.0
  }
}
```

### `GET /api/example/{example_type}`
Returns a random example message from the merged dataset.

Valid values:
- `spam`
- `safe`
- `phishing`

## Detection Logic Summary
The application uses a hybrid detection pipeline.

### Machine Learning
The model pipeline uses:
- text preprocessing,
- TF-IDF vectorization,
- a trained classifier saved as `spam_model.pkl`,
- a saved vectorizer stored as `vectorizer.pkl`.

### Heuristic / Rule-Based Scoring
Additional phishing signals are scored using `detector_config.json`, including:
- suspicious links,
- credential requests,
- account or financial terms,
- urgency and threats,
- money-related bait,
- brand impersonation,
- OTP or security code mentions,
- URL shorteners.

### Additional Heuristics
The project also checks for:
- gibberish text,
- nonsense words,
- unicode or text obfuscation,
- abnormal punctuation patterns.

These extra checks help the application detect messages that may evade a simple spam classifier.

## Training the Model Again
If you want to retrain the model, place the datasets inside the `ml/` directory and run:

```bash
python ml/spam_detection.py
```

This will:
- load and merge the datasets,
- normalize labels,
- clean the text,
- train the model,
- save `spam_model.pkl` and `vectorizer.pkl` into `ml/models/`.

## Troubleshooting
### 1. `Predictor is not available`
This usually means the backend could not find one or more required files.

Check that:
- `spam_model.pkl` exists,
- `vectorizer.pkl` exists,
- the CSV files exist,
- the folder paths match the expected project structure.

### 2. Frontend cannot connect to backend
Check that:
- the backend is running on port `8000`,
- the frontend is using the correct API path,
- your Vite proxy is configured correctly,
- CORS settings allow your frontend origin.

### 3. Invalid JSON or empty response
Check the backend console for runtime errors and verify that the API returns valid JSON.

### 4. Module import errors
Make sure you run commands from the correct folder. The safest command from the project root is:

```bash
uvicorn backend.main:app --reload
```

### 5. Charts do not update
The visualizations depend on `dataset_stats` returned by the backend. If charts remain empty, verify that:
- analysis completed successfully,
- the backend response contains `dataset_stats`,
- the predictor loaded the merged datasets.

## Notes for Assessment / Demo
This application demonstrates the full workflow required for a data-driven web application:
- user input,
- backend processing,
- machine learning plus rule-based detection,
- explainable output,
- and result visualization in a responsive frontend.

## Authors
Group project for phishing and spam detection web application.

## License
Add your chosen license here if required.
