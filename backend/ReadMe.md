# Backend - Account Takeover Detection System
## Overview
The backend part includes the prediction request and the interaction with the already trained machine learning model.

**Detection of the possibility of attacks of the type 'account takeover,'** for which the messages that may contain **phishing, harmful links, and fraudulent notifications** are intended to **obtain the user's credentials.**

The backend of the system is implemented using the **Python** and **Flask** languages, as well as the already developed machine learning model, as presented in the ML module.

---

## Backend Responsibilities

The backend process will carry out the following steps:

- The input message will be received from the API
- The received message will be preprocessed
- The received message will undergo TF-IDF transformation and will be converted to numerical features
- The features of the message will be passed to a trained machine learning model
- The message will be classified as **suspicious (possible account takeover)** or **normal**

---

## Files in this Folder

### main.py
This module is responsible for running the backend server with the help of the Flask library.

Responsibilities:
- Running the backend server
- Receiving the HTTP request from the API
- Forwarding the message to the prediction module
- Sending the classification result as a JSON object

### predictor.py
Manages the prediction process for the machine learning model.

Responsibilities:
- Loads the model that has been trained (`spam_model.pkl`)
- Loads the TF-IDF vectorizer (`vectorizer.pkl`)
- Preprocesses the messages that have been sent
- Makes a prediction on the messages that have been sent

---

## System Workflow

**System Pipeline:**
- Frontend
- API
- Backend
- Machine Learning Model
- Prediction

1. A user sends a message, or receives a message.
2. The message is sent to the backend via the API.
3. The backend receives the message, and the `predictor.py` script processes the message.
4. A machine learning model is used to analyze the message.
5. The system is able to predict whether the message is part of an **account takeover attempt**.
