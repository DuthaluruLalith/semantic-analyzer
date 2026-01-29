import torch
from transformers import BertTokenizer, BertForSequenceClassification
import PyPDF2
import re
from typing import List, Tuple

# Load BERT model and tokenizer for sentiment analysis
MODEL_NAME = "nlptown/bert-base-multilingual-uncased-sentiment"
tokenizer = BertTokenizer.from_pretrained(MODEL_NAME)
model = BertForSequenceClassification.from_pretrained(MODEL_NAME)
model.eval()


def classify_sentiment(sentence: str) -> Tuple[bool, float]:
    """
    Classify sentiment of a sentence using BERT.
    
    Args:
        sentence: Input text to classify
        
    Returns:
        Tuple of (is_positive: bool, confidence: float)
        - is_positive: True if positive sentiment, False if negative
        - confidence: Confidence score between 0 and 1
    """
    # Tokenize and prepare input
    inputs = tokenizer(
        sentence,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=512
    )
    
    # Get model prediction
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        probabilities = torch.nn.functional.softmax(logits, dim=-1)
    
    # Get predicted class and confidence
    predicted_class = torch.argmax(probabilities, dim=-1).item()
    confidence = probabilities[0][predicted_class].item()
    
    # nlptown model outputs 1-5 stars: 1-2 negative, 3 neutral, 4-5 positive
    # We'll consider 4-5 as positive (True), 1-3 as negative (False)
    is_positive = predicted_class >= 3
    
    return is_positive, confidence


def extract_sentences_from_pdf(pdf_path: str) -> List[str]:
    """
    Extract text from PDF and split into sentences.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        List of sentences extracted from the PDF
    """
    sentences = []
    
    # Read PDF
    with open(pdf_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        
        # Extract text from all pages
        full_text = ""
        for page in pdf_reader.pages:
            full_text += page.extract_text() + " "
    
    # Clean up text (remove extra whitespace)
    full_text = re.sub(r'\s+', ' ', full_text).strip()
    
    # Split into sentences using regex
    # This pattern splits on .!? followed by space and capital letter or end of string
    sentence_pattern = r'(?<=[.!?])\s+(?=[A-Z])|(?<=[.!?])$'
    raw_sentences = re.split(sentence_pattern, full_text)
    
    # Clean and filter sentences
    for sentence in raw_sentences:
        sentence = sentence.strip()
        if sentence and len(sentence) > 3:  # Filter out very short fragments
            sentences.append(sentence)
    
    return sentences


def classify_multiple_sentences(sentences: List[str]) -> List[Tuple[bool, float]]:
    """
    Classify sentiment for multiple sentences.
    
    Args:
        sentences: List of sentences to classify
        
    Returns:
        List of tuples (is_positive: bool, confidence: float) for each sentence
    """
    results = []
    
    for sentence in sentences:
        result = classify_sentiment(sentence)
        results.append(result)
    
    return results