/**
 * Voice Q&A Agent - Frontend Application
 * Claude-Inspired Design
 */

// State Management
const state = {
  isRecording: false,
  mediaRecorder: null,
  audioChunks: [],
  documents: [],
  currentTab: 'voice',
};

// DOM Elements
const elements = {
  // Tabs
  voiceTab: document.getElementById('voiceTab'),
  textTab: document.getElementById('textTab'),
  voiceContent: document.getElementById('voiceContent'),
  textContent: document.getElementById('textContent'),
  
  // Voice
  voiceButton: document.getElementById('voiceButton'),
  voiceStatus: document.getElementById('voiceStatus'),
  
  // Text
  textInput: document.getElementById('textInput'),
  textSubmit: document.getElementById('textSubmit'),
  
  // Response
  responseArea: document.getElementById('responseArea'),
  responseContent: document.getElementById('responseContent'),
  transcriptionArea: document.getElementById('transcriptionArea'),
  transcriptionText: document.getElementById('transcriptionText'),
  sourcesArea: document.getElementById('sourcesArea'),
  sourcesList: document.getElementById('sourcesList'),
  audioPlayerArea: document.getElementById('audioPlayerArea'),
  audioPlayer: document.getElementById('audioPlayer'),
  
  // Upload
  uploadZone: document.getElementById('uploadZone'),
  fileInput: document.getElementById('fileInput'),
  docList: document.getElementById('docList'),
  uploadStatus: document.getElementById('uploadStatus'),
  
  // Stats
  totalDocs: document.getElementById('totalDocs'),
  totalChunks: document.getElementById('totalChunks'),
};

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initVoiceRecording();
  initTextQuery();
  initFileUpload();
  loadStats();
});

// Tab Management
function initTabs() {
  elements.voiceTab.addEventListener('click', () => switchTab('voice'));
  elements.textTab.addEventListener('click', () => switchTab('text'));
}

function switchTab(tab) {
  state.currentTab = tab;
  
  // Update tab buttons
  elements.voiceTab.classList.toggle('active', tab === 'voice');
  elements.textTab.classList.toggle('active', tab === 'text');
  
  // Update content
  elements.voiceContent.classList.toggle('active', tab === 'voice');
  elements.textContent.classList.toggle('active', tab === 'text');
}

// Voice Recording
function initVoiceRecording() {
  // Check for secure context (localhost or HTTPS) before anything else
  if (!isSecureContext()) {
    showInsecureContextWarning();
    elements.voiceButton.disabled = true;
    elements.voiceButton.style.opacity = '0.4';
    elements.voiceButton.style.cursor = 'not-allowed';
    return;
  }

  // Check if browser supports getUserMedia at all
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    elements.voiceStatus.textContent = 'Voice not supported in this browser';
    elements.voiceButton.disabled = true;
    elements.voiceButton.style.opacity = '0.4';
    return;
  }

  elements.voiceButton.addEventListener('click', toggleRecording);
}

function isSecureContext() {
  // Browsers allow mic on: localhost, 127.0.0.1, or HTTPS
  const hostname = window.location.hostname;
  return (
    window.isSecureContext === true ||
    hostname === 'localhost' ||
    hostname === '127.0.0.1' ||
    hostname === '[::1]'
  );
}

function showInsecureContextWarning() {
  const hostname = window.location.hostname;
  elements.voiceStatus.textContent = 'Microphone blocked — not a secure context';
  showError(
    `Microphone access is blocked on <strong>${hostname}</strong>.<br><br>` +
    `Open the app at <a href="http://localhost:8000" style="color:var(--terracotta-brand);font-weight:600">` +
    `http://localhost:8000</a> instead of <strong>${window.location.host}</strong>.<br><br>` +
    `Browsers only allow microphone access on <code>localhost</code> or HTTPS.`
  );
}

async function toggleRecording() {
  if (state.isRecording) {
    stopRecording();
  } else {
    await startRecording();
  }
}

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    
    state.mediaRecorder = new MediaRecorder(stream);
    state.audioChunks = [];
    
    state.mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        state.audioChunks.push(event.data);
      }
    };
    
    state.mediaRecorder.onstop = async () => {
      const audioBlob = new Blob(state.audioChunks, { type: 'audio/wav' });
      await processVoiceQuery(audioBlob);
      
      // Stop all tracks
      stream.getTracks().forEach(track => track.stop());
    };
    
    state.mediaRecorder.start();
    state.isRecording = true;
    
    elements.voiceButton.classList.add('recording');
    elements.voiceStatus.textContent = 'Recording... Click to stop';
    
  } catch (error) {
    console.error('Microphone error:', error);
    if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
      showError(
        'Microphone permission denied.<br>' +
        'Click the camera/mic icon in the address bar and allow access, then refresh.'
      );
    } else if (error.name === 'NotFoundError') {
      showError('No microphone found. Please connect a microphone and try again.');
    } else {
      showError(`Microphone error: ${error.message}`);
    }
    elements.voiceButton.classList.remove('recording');
    state.isRecording = false;
  }
}

function stopRecording() {
  if (state.mediaRecorder && state.isRecording) {
    state.mediaRecorder.stop();
    state.isRecording = false;
    
    elements.voiceButton.classList.remove('recording');
    elements.voiceStatus.textContent = 'Processing your question...';
  }
}

async function processVoiceQuery(audioBlob) {
  try {
    showLoading();
    
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.wav');
    formData.append('language', 'en');
    
    const response = await fetch('/voice/query', {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      throw new Error(`Server error: ${response.status}`);
    }
    
    const data = await response.json();
    
    if (data.success) {
      displayResponse(data);
    } else {
      showError(data.detail || 'Failed to process voice query');
    }
    
  } catch (error) {
    console.error('Voice query error:', error);
    showError('Failed to process your question. Please try again.');
  } finally {
    elements.voiceStatus.textContent = 'Click to start recording';
  }
}

// Text Query
function initTextQuery() {
  elements.textSubmit.addEventListener('click', submitTextQuery);
  elements.textInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      submitTextQuery();
    }
  });
}

async function submitTextQuery() {
  const query = elements.textInput.value.trim();
  
  if (!query) {
    showError('Please enter a question');
    return;
  }
  
  try {
    showLoading();
    
    const formData = new FormData();
    formData.append('query', query);
    formData.append('language', 'en');
    
    const response = await fetch('/voice/query-text-to-voice', {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      throw new Error(`Server error: ${response.status}`);
    }
    
    const data = await response.json();
    
    if (data.success) {
      // Display as if it was a voice query
      displayResponse({
        ...data,
        transcribed_text: query,
      });
    } else {
      showError(data.detail || 'Failed to process query');
    }
    
  } catch (error) {
    console.error('Text query error:', error);
    showError('Failed to process your question. Please try again.');
  }
}

// Display Response
function displayResponse(data) {
  // Show transcription
  if (data.transcribed_text) {
    elements.transcriptionArea.classList.remove('hidden');
    elements.transcriptionText.textContent = data.transcribed_text;
  }
  
  // Show answer
  elements.responseContent.textContent = data.answer;
  elements.responseContent.classList.remove('empty');
  
  // Show sources
  if (data.sources && data.sources.length > 0) {
    elements.sourcesArea.classList.remove('hidden');
    elements.sourcesList.innerHTML = data.sources.map(source => `
      <div class="source-item">
        <span class="source-name">${source.filename}</span>
        <span class="source-score">Score: ${(source.score * 100).toFixed(1)}%</span>
      </div>
    `).join('');
  } else {
    elements.sourcesArea.classList.add('hidden');
  }
  
  // Play audio
  if (data.audio_base64) {
    elements.audioPlayerArea.classList.remove('hidden');
    const audioSrc = `data:audio/mpeg;base64,${data.audio_base64}`;
    elements.audioPlayer.src = audioSrc;
    elements.audioPlayer.play();
  }
}

// File Upload
function initFileUpload() {
  elements.uploadZone.addEventListener('click', () => elements.fileInput.click());
  elements.fileInput.addEventListener('change', handleFileSelect);
  
  // Drag and drop
  elements.uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    elements.uploadZone.classList.add('dragover');
  });
  
  elements.uploadZone.addEventListener('dragleave', () => {
    elements.uploadZone.classList.remove('dragover');
  });
  
  elements.uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    elements.uploadZone.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      uploadFile(files[0]);
    }
  });
}

function handleFileSelect(event) {
  const file = event.target.files[0];
  if (file) {
    uploadFile(file);
  }
}

async function uploadFile(file) {
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    showError('Please upload a PDF file');
    return;
  }
  
  try {
    showUploadStatus('Uploading and processing PDF...');
    
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch('/pdf/upload', {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      throw new Error(`Upload failed: ${response.status}`);
    }
    
    const data = await response.json();
    
    if (data.success) {
      showUploadStatus(`Success! ${data.num_chunks} chunks indexed.`, 'success');
      addDocumentToList(data);
      loadStats();
    } else {
      showError(data.detail || 'Upload failed');
    }
    
  } catch (error) {
    console.error('Upload error:', error);
    showError('Failed to upload PDF. Please try again.');
  }
  
  // Reset file input
  elements.fileInput.value = '';
}

function addDocumentToList(doc) {
  const docHtml = `
    <div class="doc-item" data-id="${doc.document_id}">
      <div class="doc-info">
        <div class="doc-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6z"/>
          </svg>
        </div>
        <div>
          <div class="doc-name">${doc.filename}</div>
          <div class="doc-meta">${doc.num_chunks} chunks</div>
        </div>
      </div>
      <button class="btn btn-secondary" onclick="deleteDocument('${doc.document_id}')">
        Delete
      </button>
    </div>
  `;
  
  elements.docList.insertAdjacentHTML('beforeend', docHtml);
}

async function deleteDocument(documentId) {
  try {
    const response = await fetch(`/pdf/${documentId}`, {
      method: 'DELETE',
    });
    
    if (response.ok) {
      const docEl = document.querySelector(`[data-id="${documentId}"]`);
      if (docEl) {
        docEl.remove();
      }
      loadStats();
    }
  } catch (error) {
    console.error('Delete error:', error);
  }
}

// Stats
async function loadStats() {
  try {
    const response = await fetch('/pdf/stats');
    const data = await response.json();
    
    elements.totalChunks.textContent = data.total_chunks || 0;
    
    // Count documents (rough estimate from chunks)
    const docCount = document.querySelectorAll('.doc-item').length;
    elements.totalDocs.textContent = docCount;
    
  } catch (error) {
    console.error('Stats error:', error);
  }
}

// UI Helpers
function showLoading() {
  elements.responseContent.innerHTML = `
    <div class="loading">
      <div class="spinner"></div>
      <span>Processing your question...</span>
    </div>
  `;
  elements.transcriptionArea.classList.add('hidden');
  elements.sourcesArea.classList.add('hidden');
  elements.audioPlayerArea.classList.add('hidden');
}

function showError(message) {
  elements.responseContent.innerHTML = `
    <div class="alert alert-error">${message}</div>
  `;
}

function showUploadStatus(message, type = 'info') {
  elements.uploadStatus.textContent = message;
  elements.uploadStatus.className = `alert ${type === 'success' ? 'alert-success' : ''}`;
  elements.uploadStatus.classList.remove('hidden');
  
  if (type === 'success') {
    setTimeout(() => {
      elements.uploadStatus.classList.add('hidden');
    }, 3000);
  }
}

// Make deleteDocument available globally
window.deleteDocument = deleteDocument;
