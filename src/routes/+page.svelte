<script lang="ts">
    import { onMount } from 'svelte';

    type Mode = 'chat' | 'pdf' | 'advanced';
    let currentMode: Mode = 'chat';

    // Chat mode variables
    let chatInput = '';
    let chatMessages: Array<{
        type: 'user' | 'bot';
        text: string;
        sentiment?: string;
        confidence?: number;
        isPositive?: boolean;
    }> = [];
    let isProcessing = false;

    // PDF mode variables
    let selectedFile: File | null = null;
    let pdfResults: any = null;
    let isAnalyzing = false;
    let dragOver = false;

    // Advanced text analysis variables
    let paragraphInput = '';
    let paragraphResults: any = null;
    let isAnalyzingParagraph = false;

    const API_URL = 'http://localhost:8000';

    async function handleChatSubmit() {
        if (!chatInput.trim() || isProcessing) return;

        const userMessage = chatInput.trim();
        chatMessages = [...chatMessages, { type: 'user', text: userMessage }];
        chatInput = '';
        isProcessing = true;

        try {
            const response = await fetch(`${API_URL}/classify/sentence`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ sentence: userMessage })
            });

            if (!response.ok) throw new Error('Failed to classify sentence');

            const data = await response.json();
            chatMessages = [
                ...chatMessages,
                {
                    type: 'bot',
                    text: data.sentence,
                    sentiment: data.sentiment,
                    confidence: data.confidence,
                    isPositive: data.is_positive
                }
            ];
        } catch (error) {
            chatMessages = [
                ...chatMessages,
                { type: 'bot', text: 'Error analyzing sentiment. Please try again.' }
            ];
        } finally {
            isProcessing = false;
        }
    }

    function handleFileSelect(event: Event) {
        const target = event.target as HTMLInputElement;
        if (target.files && target.files[0]) {
            selectedFile = target.files[0];
        }
    }

    function handleDrop(event: DragEvent) {
        event.preventDefault();
        dragOver = false;
        if (event.dataTransfer?.files && event.dataTransfer.files[0]) {
            selectedFile = event.dataTransfer.files[0];
        }
    }

    function handleDragOver(event: DragEvent) {
        event.preventDefault();
        dragOver = true;
    }

    function handleDragLeave() {
        dragOver = false;
    }

    async function handlePDFUpload() {
        if (!selectedFile || isAnalyzing) return;

        isAnalyzing = true;
        pdfResults = null;

        try {
            const formData = new FormData();
            formData.append('file', selectedFile);

            const response = await fetch(`${API_URL}/classify/pdf`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Failed to analyze PDF');

            pdfResults = await response.json();
        } catch (error) {
            alert('Error analyzing PDF. Please try again.');
        } finally {
            isAnalyzing = false;
        }
    }

    async function handleParagraphAnalysis() {
        if (!paragraphInput.trim() || isAnalyzingParagraph) return;

        isAnalyzingParagraph = true;
        paragraphResults = null;

        try {
            // Split paragraph into sentences using simple regex
            const sentences = paragraphInput
                .split(/[.!?]+/)
                .map(s => s.trim())
                .filter(s => s.length > 0);

            if (sentences.length === 0) {
                alert('No sentences found in the paragraph.');
                return;
            }

            const response = await fetch(`${API_URL}/classify/sentences`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ sentences })
            });

            if (!response.ok) throw new Error('Failed to analyze paragraph');

            const results = await response.json();

            // Calculate summary statistics
            const positiveCount = results.filter((r: any) => r.is_positive).length;
            const negativeCount = results.length - positiveCount;
            const overallSentiment = positiveCount > negativeCount ? 'positive' : 
                                     positiveCount < negativeCount ? 'negative' : 'neutral';

            paragraphResults = {
                total_sentences: results.length,
                positive_count: positiveCount,
                negative_count: negativeCount,
                overall_sentiment: overallSentiment,
                results: results
            };
        } catch (error) {
            alert('Error analyzing paragraph. Please try again.');
        } finally {
            isAnalyzingParagraph = false;
        }
    }

    function clearPDF() {
        selectedFile = null;
        pdfResults = null;
    }

    function clearParagraph() {
        paragraphInput = '';
        paragraphResults = null;
    }

    function switchMode(mode: Mode) {
        currentMode = mode;
        // Clear data when switching modes
        if (mode === 'chat') {
            clearPDF();
            clearParagraph();
        } else if (mode === 'pdf') {
            chatMessages = [];
            chatInput = '';
            clearParagraph();
        } else {
            chatMessages = [];
            chatInput = '';
            clearPDF();
        }
    }
</script>

<svelte:head>
    <title>Sentiment Classifier</title>
</svelte:head>

<main class="container">
    <header class="header">
        <div class="logo">
            <svg
                width="32"
                height="32"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
            >
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
            </svg>
            <h1>Sentiment Classifier</h1>
        </div>
        <p class="subtitle">AI-powered sentiment analysis using BERT</p>
    </header>

    <div class="mode-selector">
        <button
            class="mode-btn"
            class:active={currentMode === 'chat'}
            on:click={() => switchMode('chat')}
        >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
            </svg>
            Text Analysis
        </button>
        <button
            class="mode-btn"
            class:active={currentMode === 'advanced'}
            on:click={() => switchMode('advanced')}
        >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path d="M4 7h16M4 12h16M4 17h10" />
            </svg>
            Advanced Text
        </button>
        <button
            class="mode-btn"
            class:active={currentMode === 'pdf'}
            on:click={() => switchMode('pdf')}
        >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <path d="M14 2v6h6" />
            </svg>
            PDF Analysis
        </button>
    </div>

    <div class="content">
        {#if currentMode === 'chat'}
            <div class="chat-container">
                <div class="chat-messages">
                    {#if chatMessages.length === 0}
                        <div class="empty-state">
                            <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                            </svg>
                            <p>Start by typing a sentence to analyze its sentiment</p>
                        </div>
                    {:else}
                        {#each chatMessages as message, i}
                            <div class="message {message.type}">
                                {#if message.type === 'user'}
                                    <div class="message-content user-message">
                                        <p>{message.text}</p>
                                    </div>
                                {:else}
                                    <div class="message-content bot-message">
                                        {#if message.sentiment}
                                            <div class="sentiment-badge {message.sentiment}">
                                                {#if message.isPositive}
                                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                                                        <circle cx="12" cy="12" r="10" />
                                                        <path
                                                            d="M8 14s1.5 2 4 2 4-2 4-2"
                                                            stroke="white"
                                                            fill="none"
                                                            stroke-width="2"
                                                        />
                                                        <circle cx="9" cy="9" r="1" fill="white" />
                                                        <circle cx="15" cy="9" r="1" fill="white" />
                                                    </svg>
                                                {:else}
                                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                                                        <circle cx="12" cy="12" r="10" />
                                                        <path
                                                            d="M8 16s1.5-2 4-2 4 2 4 2"
                                                            stroke="white"
                                                            fill="none"
                                                            stroke-width="2"
                                                        />
                                                        <circle cx="9" cy="9" r="1" fill="white" />
                                                        <circle cx="15" cy="9" r="1" fill="white" />
                                                    </svg>
                                                {/if}
                                                {message.sentiment.toUpperCase()}
                                            </div>
                                            <p class="confidence">
                                                Confidence: {(message.confidence * 100).toFixed(1)}%
                                            </p>
                                        {:else}
                                            <p>{message.text}</p>
                                        {/if}
                                    </div>
                                {/if}
                            </div>
                        {/each}
                    {/if}
                </div>

                <form class="chat-input-container" on:submit|preventDefault={handleChatSubmit}>
                    <input
                        type="text"
                        class="chat-input"
                        placeholder="Type a sentence to analyze..."
                        bind:value={chatInput}
                        disabled={isProcessing}
                    />
                    <button type="submit" class="send-btn" disabled={isProcessing || !chatInput.trim()}>
                        {#if isProcessing}
                            <div class="spinner"></div>
                        {:else}
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                                <path d="M22 2L11 13" />
                                <path d="M22 2L15 22L11 13L2 9L22 2Z" />
                            </svg>
                        {/if}
                    </button>
                </form>
            </div>
        {:else if currentMode === 'advanced'}
            <div class="advanced-container">
                {#if !paragraphResults}
                    <div class="paragraph-input-area">
                        <h2>Advanced Text Analysis</h2>
                        <p class="description">Enter a paragraph and we'll analyze each sentence individually</p>
                        
                        <textarea
                            class="paragraph-textarea"
                            placeholder="Paste your paragraph here. It will be automatically split into sentences and analyzed..."
                            bind:value={paragraphInput}
                            disabled={isAnalyzingParagraph}
                        ></textarea>

                        <div class="analysis-actions">
                            <button 
                                class="btn-primary" 
                                on:click={handleParagraphAnalysis} 
                                disabled={isAnalyzingParagraph || !paragraphInput.trim()}
                            >
                                {#if isAnalyzingParagraph}
                                    <div class="spinner"></div>
                                    Analyzing...
                                {:else}
                                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                                        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                                        <path d="M22 4L12 14.01l-3-3" />
                                    </svg>
                                    Analyze Paragraph
                                {/if}
                            </button>
                        </div>
                    </div>
                {:else}
                    <div class="results-container">
                        <div class="results-header">
                            <h2>Analysis Results</h2>
                            <button class="btn-secondary" on:click={clearParagraph}>New Analysis</button>
                        </div>

                        <div class="summary-cards">
                            <div class="summary-card">
                                <div class="card-label">Total Sentences</div>
                                <div class="card-value">{paragraphResults.total_sentences}</div>
                            </div>
                            <div class="summary-card positive">
                                <div class="card-label">Positive</div>
                                <div class="card-value">{paragraphResults.positive_count}</div>
                            </div>
                            <div class="summary-card negative">
                                <div class="card-label">Negative</div>
                                <div class="card-value">{paragraphResults.negative_count}</div>
                            </div>
                            <div class="summary-card {paragraphResults.overall_sentiment}">
                                <div class="card-label">Overall</div>
                                <div class="card-value">{paragraphResults.overall_sentiment.toUpperCase()}</div>
                            </div>
                        </div>

                        <div class="sentences-list">
                            <h3>Sentence-by-Sentence Analysis</h3>
                            {#each paragraphResults.results as result, i}
                                <div class="sentence-item">
                                    <div class="sentence-header">
                                        <span class="sentence-number">#{i + 1}</span>
                                        <span class="sentiment-tag {result.sentiment}">
                                            {result.sentiment}
                                        </span>
                                        <span class="confidence-text">{(result.confidence * 100).toFixed(1)}%</span>
                                    </div>
                                    <p class="sentence-text">{result.sentence}</p>
                                </div>
                            {/each}
                        </div>
                    </div>
                {/if}
            </div>
        {:else}
            <div class="pdf-container">
                {#if !pdfResults}
                    <div
                        class="upload-area"
                        class:drag-over={dragOver}
                        on:drop={handleDrop}
                        on:dragover={handleDragOver}
                        on:dragleave={handleDragLeave}
                    >
                        <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                            <path d="M14 2v6h6" />
                            <path d="M12 18v-6" />
                            <path d="M9 15l3-3 3 3" />
                        </svg>

                        {#if selectedFile}
                            <p class="file-name">{selectedFile.name}</p>
                            <div class="file-actions">
                                <button class="btn-primary" on:click={handlePDFUpload} disabled={isAnalyzing}>
                                    {#if isAnalyzing}
                                        <div class="spinner"></div>
                                        Analyzing...
                                    {:else}
                                        Analyze PDF
                                    {/if}
                                </button>
                                <button class="btn-secondary" on:click={clearPDF} disabled={isAnalyzing}>
                                    Clear
                                </button>
                            </div>
                        {:else}
                            <p>Drag and drop a PDF file here</p>
                            <p class="or-text">or</p>
                            <label class="btn-primary">
                                Choose File
                                <input
                                    type="file"
                                    accept=".pdf"
                                    on:change={handleFileSelect}
                                    style="display: none;"
                                />
                            </label>
                        {/if}
                    </div>
                {:else}
                    <div class="results-container">
                        <div class="results-header">
                            <h2>Analysis Results</h2>
                            <button class="btn-secondary" on:click={clearPDF}>New Analysis</button>
                        </div>

                        <div class="summary-cards">
                            <div class="summary-card">
                                <div class="card-label">Total Sentences</div>
                                <div class="card-value">{pdfResults.total_sentences}</div>
                            </div>
                            <div class="summary-card positive">
                                <div class="card-label">Positive</div>
                                <div class="card-value">{pdfResults.positive_count}</div>
                            </div>
                            <div class="summary-card negative">
                                <div class="card-label">Negative</div>
                                <div class="card-value">{pdfResults.negative_count}</div>
                            </div>
                            <div class="summary-card {pdfResults.overall_sentiment}">
                                <div class="card-label">Overall</div>
                                <div class="card-value">{pdfResults.overall_sentiment.toUpperCase()}</div>
                            </div>
                        </div>

                        <div class="sentences-list">
                            <h3>Detailed Analysis</h3>
                            {#each pdfResults.results as result, i}
                                <div class="sentence-item">
                                    <div class="sentence-header">
                                        <span class="sentence-number">#{i + 1}</span>
                                        <span class="sentiment-tag {result.sentiment}">
                                            {result.sentiment}
                                        </span>
                                        <span class="confidence-text">{(result.confidence * 100).toFixed(1)}%</span>
                                    </div>
                                    <p class="sentence-text">{result.sentence}</p>
                                </div>
                            {/each}
                        </div>
                    </div>
                {/if}
            </div>
        {/if}
    </div>
</main>

<style>
    :global(body) {
        margin: 0;
        padding: 0;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial,
            sans-serif;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        min-height: 100vh;
    }

    .container {
        max-width: 1000px;
        margin: 0 auto;
        padding: 2rem;
        min-height: 100vh;
    }

    .header {
        text-align: center;
        margin-bottom: 2rem;
        color: white;
    }

    .logo {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.75rem;
        margin-bottom: 0.5rem;
    }

    .logo h1 {
        margin: 0;
        font-size: 2rem;
        font-weight: 600;
        letter-spacing: -0.5px;
    }

    .subtitle {
        margin: 0;
        opacity: 0.9;
        font-size: 0.95rem;
    }

    .mode-selector {
        display: flex;
        gap: 1rem;
        justify-content: center;
        margin-bottom: 2rem;
        flex-wrap: wrap;
    }

    .mode-btn {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.75rem 1.5rem;
        background: rgba(255, 255, 255, 0.1);
        color: white;
        border: 2px solid rgba(255, 255, 255, 0.2);
        border-radius: 12px;
        font-size: 1rem;
        cursor: pointer;
        transition: all 0.3s ease;
        backdrop-filter: blur(10px);
    }

    .mode-btn:hover {
        background: rgba(255, 255, 255, 0.2);
        transform: translateY(-2px);
    }

    .mode-btn.active {
        background: white;
        color: #667eea;
        border-color: white;
    }

    .content {
        background: white;
        border-radius: 16px;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        overflow: hidden;
        min-height: 500px;
    }

    .chat-container {
        display: flex;
        flex-direction: column;
        height: 600px;
    }

    .chat-messages {
        flex: 1;
        overflow-y: auto;
        padding: 2rem;
        display: flex;
        flex-direction: column;
        gap: 1rem;
    }

    .empty-state {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 100%;
        color: #94a3b8;
        text-align: center;
    }

    .empty-state svg {
        margin-bottom: 1rem;
        opacity: 0.5;
    }

    .message {
        display: flex;
        animation: slideIn 0.3s ease;
    }

    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .message.user {
        justify-content: flex-end;
    }

    .message-content {
        max-width: 70%;
        padding: 1rem 1.25rem;
        border-radius: 12px;
        line-height: 1.5;
    }

    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }

    .bot-message {
        background: #f1f5f9;
        color: #1e293b;
    }

    .sentiment-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1rem;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.875rem;
        margin-bottom: 0.5rem;
    }

    .sentiment-badge.positive {
        background: #10b981;
        color: white;
    }

    .sentiment-badge.negative {
        background: #ef4444;
        color: white;
    }

    .confidence {
        font-size: 0.875rem;
        color: #64748b;
        margin: 0.5rem 0 0 0;
    }

    .chat-input-container {
        display: flex;
        gap: 1rem;
        padding: 1.5rem;
        border-top: 1px solid #e2e8f0;
        background: #f8fafc;
    }

    .chat-input {
        flex: 1;
        padding: 0.875rem 1.25rem;
        border: 2px solid #e2e8f0;
        border-radius: 12px;
        font-size: 1rem;
        transition: all 0.3s ease;
    }

    .chat-input:focus {
        outline: none;
        border-color: #667eea;
    }

    .send-btn {
        padding: 0.875rem 1.5rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        cursor: pointer;
        transition: all 0.3s ease;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .send-btn:hover:not(:disabled) {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    }

    .send-btn:disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }

    .advanced-container {
        padding: 2rem;
        min-height: 600px;
    }

    .paragraph-input-area {
        max-width: 800px;
        margin: 0 auto;
    }

    .paragraph-input-area h2 {
        color: #1e293b;
        margin: 0 0 0.5rem 0;
    }

    .description {
        color: #64748b;
        margin: 0 0 2rem 0;
    }

    .paragraph-textarea {
        width: 100%;
        min-height: 300px;
        padding: 1.25rem;
        border: 2px solid #e2e8f0;
        border-radius: 12px;
        font-size: 1rem;
        font-family: inherit;
        line-height: 1.6;
        resize: vertical;
        transition: all 0.3s ease;
    }

    .paragraph-textarea:focus {
        outline: none;
        border-color: #667eea;
    }

    .paragraph-textarea:disabled {
        background: #f8fafc;
        cursor: not-allowed;
    }

    .analysis-actions {
        margin-top: 1.5rem;
        display: flex;
        justify-content: center;
    }

    .pdf-container {
        padding: 2rem;
        min-height: 600px;
    }

    .upload-area {
        border: 3px dashed #cbd5e1;
        border-radius: 16px;
        padding: 4rem 2rem;
        text-align: center;
        transition: all 0.3s ease;
        cursor: pointer;
    }

    .upload-area.drag-over {
        border-color: #667eea;
        background: #f8fafc;
    }

    .upload-area svg {
        color: #94a3b8;
        margin-bottom: 1rem;
    }

    .upload-area p {
        color: #64748b;
        margin: 0.5rem 0;
    }

    .or-text {
        color: #cbd5e1;
        margin: 1rem 0;
        font-weight: 600;
    }

    .file-name {
        font-weight: 600;
        color: #1e293b;
        margin: 1rem 0;
    }

    .file-actions {
        display: flex;
        gap: 1rem;
        justify-content: center;
        margin-top: 1.5rem;
    }

    .btn-primary,
    .btn-secondary {
        padding: 0.875rem 2rem;
        border-radius: 12px;
        font-size: 1rem;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s ease;
        border: none;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .btn-primary {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }

    .btn-primary:hover:not(:disabled) {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    }

    .btn-secondary {
        background: #e2e8f0;
        color: #475569;
    }

    .btn-secondary:hover:not(:disabled) {
        background: #cbd5e1;
    }

    .btn-primary:disabled,
    .btn-secondary:disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }

    .spinner {
        width: 20px;
        height: 20px;
        border: 3px solid rgba(255, 255, 255, 0.3);
        border-top-color: white;
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
    }

    @keyframes spin {
        to {
            transform: rotate(360deg);
        }
    }

    .results-container {
        animation: fadeIn 0.5s ease;
    }

    @keyframes fadeIn {
        from {
            opacity: 0;
        }
        to {
            opacity: 1;
        }
    }

    .results-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 2rem;
    }

    .results-header h2 {
        margin: 0;
        color: #1e293b;
    }

    .summary-cards {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem;
        margin-bottom: 2rem;
    }

    .summary-card {
        padding: 1.5rem;
        background: #f8fafc;
        border-radius: 12px;
        text-align: center;
        border: 2px solid #e2e8f0;
    }

    .summary-card.positive {
        background: #ecfdf5;
        border-color: #10b981;
    }

    .summary-card.negative {
        background: #fef2f2;
        border-color: #ef4444;
    }

    .summary-card.neutral {
        background: #fffbeb;
        border-color: #f59e0b;
    }

    .card-label {
        font-size: 0.875rem;
        color: #64748b;
        margin-bottom: 0.5rem;
        font-weight: 500;
    }

    .card-value {
        font-size: 2rem;
        font-weight: 700;
        color: #1e293b;
    }

    .summary-card.positive .card-value {
        color: #10b981;
    }

    .summary-card.negative .card-value {
        color: #ef4444;
    }

    .summary-card.neutral .card-value {
        color: #f59e0b;
    }

    .sentences-list {
        margin-top: 2rem;
    }

    .sentences-list h3 {
        color: #1e293b;
        margin-bottom: 1rem;
    }

    .sentence-item {
        background: #f8fafc;
        padding: 1.25rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        border-left: 4px solid #e2e8f0;
    }

    .sentence-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 0.75rem;
    }

    .sentence-number {
        font-weight: 700;
        color: #94a3b8;
        font-size: 0.875rem;
    }

    .sentiment-tag {
        padding: 0.25rem 0.75rem;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
    }

    .sentiment-tag.positive {
        background: #10b981;
        color: white;
    }

    .sentiment-tag.negative {
        background: #ef4444;
        color: white;
    }

    .confidence-text {
        margin-left: auto;
        color: #64748b;
        font-size: 0.875rem;
        font-weight: 600;
    }

    .sentence-text {
        color: #475569;
        line-height: 1.6;
        margin: 0;
    }
</style>