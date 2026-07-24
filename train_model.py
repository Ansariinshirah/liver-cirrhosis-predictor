import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
import warnings
warnings.filterwarnings('ignore')

def load_and_preprocess_data(file_path):
    df = pd.read_csv(file_path)
    
    # Handle missing values
    df['Gender'].fillna('Male', inplace=True)
    df.fillna(df.median(numeric_only=True), inplace=True)
    
    # Encode categorical variables
    le = LabelEncoder()
    df['Gender'] = le.fit_transform(df['Gender'])
    
    X = df.drop('Selector', axis=1)
    y = df['Selector']
    
    return X, y, le

def train_models(X_train, y_train):
    models = {
        'Logistic Regression': LogisticRegression(random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),
        'Gradient Boosting': GradientBoostingClassifier(random_state=42)
    }
    
    trained_models = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        trained_models[name] = model
    
    return trained_models

def main():
    # Load and preprocess data
    X, y, le = load_and_preprocess_data('data/liver_cirrhosis_dataset.csv')
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train models
    models = train_models(X_train_scaled, y_train)
    
    # Evaluate models
    best_model = None
    best_score = 0
    
    for name, model in models.items():
        y_pred = model.predict(X_test_scaled)
        score = accuracy_score(y_test, y_pred)
        print(f"{name} Accuracy: {score:.4f}")
        
        if score > best_score:
            best_score = score
            best_model = model
    
    # Save best model and scaler
    joblib.dump(best_model, 'model/liver_cirrhosis_model.pkl')
    joblib.dump(scaler, 'model/scaler.pkl')
    joblib.dump(le, 'model/label_encoder.pkl')
    
    print(f"\n✅ Best Model: {best_model.__class__.__name__} with accuracy: {best_score:.4f}")
    print("Model, scaler, and encoder saved successfully!")

if __name__ == "__main__":
    main()