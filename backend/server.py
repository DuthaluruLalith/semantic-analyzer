from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import os
import tempfile
from bert_functions import (
    classify_sentiment,
    extract_sentences_from_pdf,
    classify_multiple_sentences
)

app = FastAPI(
    title="Sentiment Classifier API",
    description="API for sentiment analysis using BERT",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class SentenceRequest(BaseModel):
    sentence: str

class SentimentResponse(BaseModel):
    sentence: str
    is_positive: bool
    confidence: float
    sentiment: str  # "positive" or "negative"

class MultipleSentencesRequest(BaseModel):
    sentences: List[str]

class PDFAnalysisResponse(BaseModel):
    total_sentences: int
    positive_count: int
    negative_count: int
    overall_sentiment: str
    results: List[SentimentResponse]

class HealthResponse(BaseModel):
    status: str
    message: str


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - API health check"""
    return {
        "status": "ok",
        "message": "Sentiment Classifier API is running"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "All systems operational"
    }


@app.post("/classify/sentence", response_model=SentimentResponse)
async def classify_single_sentence(request: SentenceRequest):
    """
    Classify sentiment of a single sentence.
    
    Args:
        request: JSON with 'sentence' field
        
    Returns:
        Sentiment analysis result with confidence score
    """
    try:
        if not request.sentence or not request.sentence.strip():
            raise HTTPException(status_code=400, detail="Sentence cannot be empty")
        
        is_positive, confidence = classify_sentiment(request.sentence)
        
        return {
            "sentence": request.sentence,
            "is_positive": is_positive,
            "confidence": round(confidence, 4),
            "sentiment": "positive" if is_positive else "negative"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing sentence: {str(e)}")


@app.post("/classify/sentences", response_model=List[SentimentResponse])
async def classify_sentences(request: MultipleSentencesRequest):
    """
    Classify sentiment of multiple sentences.
    
    Args:
        request: JSON with 'sentences' array
        
    Returns:
        List of sentiment analysis results
    """
    try:
        if not request.sentences:
            raise HTTPException(status_code=400, detail="Sentences array cannot be empty")
        
        results = classify_multiple_sentences(request.sentences)
        
        response = []
        for sentence, (is_positive, confidence) in zip(request.sentences, results):
            response.append({
                "sentence": sentence,
                "is_positive": is_positive,
                "confidence": round(confidence, 4),
                "sentiment": "positive" if is_positive else "negative"
            })
        
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing sentences: {str(e)}")


@app.post("/classify/pdf", response_model=PDFAnalysisResponse)
async def classify_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF file and get sentiment analysis for all sentences.
    
    Args:
        file: PDF file upload
        
    Returns:
        Complete analysis with all sentences and their sentiments
    """
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        # Create temporary file to save uploaded PDF
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Extract sentences from PDF
            sentences = extract_sentences_from_pdf(temp_file_path)
            
            if not sentences:
                raise HTTPException(status_code=400, detail="No text found in PDF")
            
            # Classify all sentences
            results = classify_multiple_sentences(sentences)
            
            # Prepare response
            response_results = []
            positive_count = 0
            negative_count = 0
            
            for sentence, (is_positive, confidence) in zip(sentences, results):
                if is_positive:
                    positive_count += 1
                else:
                    negative_count += 1
                
                response_results.append({
                    "sentence": sentence,
                    "is_positive": is_positive,
                    "confidence": round(confidence, 4),
                    "sentiment": "positive" if is_positive else "negative"
                })
            
            # Determine overall sentiment
            overall_sentiment = "positive" if positive_count > negative_count else "negative"
            if positive_count == negative_count:
                overall_sentiment = "neutral"
            
            return {
                "total_sentences": len(sentences),
                "positive_count": positive_count,
                "negative_count": negative_count,
                "overall_sentiment": overall_sentiment,
                "results": response_results
            }
        
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


@app.post("/classify/pdf/summary")
async def classify_pdf_summary(file: UploadFile = File(...)):
    """
    Upload a PDF file and get a summary of sentiment analysis.
    
    Args:
        file: PDF file upload
        
    Returns:
        Summary statistics without individual sentences
    """
    try:
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            sentences = extract_sentences_from_pdf(temp_file_path)
            
            if not sentences:
                raise HTTPException(status_code=400, detail="No text found in PDF")
            
            results = classify_multiple_sentences(sentences)
            
            positive_count = sum(1 for is_pos, _ in results if is_pos)
            negative_count = len(results) - positive_count
            
            avg_confidence = sum(conf for _, conf in results) / len(results)
            
            overall_sentiment = "positive" if positive_count > negative_count else "negative"
            if positive_count == negative_count:
                overall_sentiment = "neutral"
            
            return {
                "total_sentences": len(sentences),
                "positive_count": positive_count,
                "negative_count": negative_count,
                "positive_percentage": round((positive_count / len(results)) * 100, 2),
                "negative_percentage": round((negative_count / len(results)) * 100, 2),
                "average_confidence": round(avg_confidence, 4),
                "overall_sentiment": overall_sentiment
            }
        
        finally:
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)