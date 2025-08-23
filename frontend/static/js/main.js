// frontend/static/js/main.js

class ResumeApp {
    constructor() {
        this.currentJobs = [];
        this.filteredJobs = [];
        this.currentJobModal = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.setupDragAndDrop();
    }

    bindEvents() {
        // File upload events
        const fileInput = document.getElementById('fileInput');
        const uploadArea = document.getElementById('uploadArea');
        const form = document.getElementById('resumeForm');

        uploadArea.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', this.handleFileSelect.bind(this));
        form.addEventListener('submit', this.handleFormSubmit.bind(this));

        // Filter events
        const sourceFilter = document.getElementById('sourceFilter');
        const locationFilter = document.getElementById('locationFilter');
        
        if (sourceFilter) sourceFilter.addEventListener('change', this.filterJobs.bind(this));
        if (locationFilter) locationFilter.addEventListener('change', this.filterJobs.bind(this));

        // Modal events
        window.addEventListener('click', this.handleModalClick.bind(this));
    }

    setupDragAndDrop() {
        const uploadArea = document.getElementById('uploadArea');

        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            uploadArea.addEventListener(eventName, this.preventDefaults, false);
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            uploadArea.addEventListener(eventName, () => {
                uploadArea.classList.add('drag-over');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            uploadArea.addEventListener(eventName, () => {
                uploadArea.classList.remove('drag-over');
            }, false);
        });

        uploadArea.addEventListener('drop', this.handleDrop.bind(this), false);
    }

    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    handleDrop(e) {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            this.handleFileSelect({ target: { files: files } });
        }
    }

    handleFileSelect(e) {
        const file = e.target.files[0];
        if (!file) return;

        if (!file.name.toLowerCase().endsWith('.pdf')) {
            this.showError('Please select a PDF file.');
            return;
        }

        if (file.size > 10 * 1024 * 1024) { // 10MB limit
            this.showError('File size must be less than 10MB.');
            return;
        }

        // Update UI to show selected file
        const uploadText = document.querySelector('.upload-text');
        uploadText.innerHTML = `
            <h3><i class="fas fa-file-pdf"></i> ${file.name}</h3>
            <p>File selected. Click "Analyze Resume" to continue.</p>
        `;

        // Enable submit button
        const submitBtn = document.getElementById('submitBtn');
        submitBtn.disabled = false;
    }

    async handleFormSubmit(e) {
        e.preventDefault();
        
        const fileInput = document.getElementById('fileInput');
        const file = fileInput.files[0];
        
        if (!file) {
            this.showError('Please select a PDF file.');
            return;
        }

        const formData = new FormData();
        formData.append('file', file);
        formData.append('location', document.getElementById('location').value);
        formData.append('additional_skills', document.getElementById('skills').value);

        this.showLoading();

        try {
            const response = await fetch('/api/classify-resume', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                this.showResults(result);
            } else {
                this.showError(result.error || 'An error occurred while processing your resume.');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showError('Network error. Please check your connection and try again.');
        }
    }

    showLoading() {
        // Hide other sections
        document.getElementById('resultsSection').style.display = 'none';
        document.getElementById('errorSection').style.display = 'none';
        
        // Show loading section
        const loadingSection = document.getElementById('loadingSection');
        loadingSection.style.display = 'block';

        // Animate loading steps
        this.animateLoadingSteps();
        
        // Disable submit button
        const submitBtn = document.getElementById('submitBtn');
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    }

    animateLoadingSteps() {
        const steps = ['step1', 'step2', 'step3', 'step4'];
        let currentStep = 0;

        const animateStep = () => {
            if (currentStep > 0) {
                const prevStep = document.getElementById(steps[currentStep - 1]);
                prevStep.classList.remove('active');
                prevStep.classList.add('completed');
            }

            if (currentStep < steps.length) {
                const step = document.getElementById(steps[currentStep]);
                step.classList.add('active');
                currentStep++;
                setTimeout(animateStep, 1500);
            }
        };

        animateStep();
    }

    showResults(result) {
        // Hide loading and error sections
        document.getElementById('loadingSection').style.display = 'none';
        document.getElementById('errorSection').style.display = 'none';
        
        // Show results section
        const resultsSection = document.getElementById('resultsSection');
        resultsSection.style.display = 'block';

        // Display classification result
        this.displayClassification(result.classification);

        // Display AI recommendations
        if (result.ai_recommendations) {
            this.displayRecommendations(result.ai_recommendations);
        }

        // Display job listings
        if (result.job_listings && result.job_listings.length > 0) {
            this.displayJobs(result.job_listings);
        }

        // Scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth' });

        // Reset submit button
        const submitBtn = document.getElementById('submitBtn');
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-search"></i> Analyze Resume & Find Jobs';
    }

    displayClassification(classification) {
        const categoryName = document.getElementById('categoryName');
        const confidenceFill = document.getElementById('confidenceFill');
        const confidenceText = document.getElementById('confidenceText');
        const categoryIcon = document.getElementById('categoryIcon');

        categoryName.textContent = classification.category;
        
        if (classification.confidence) {
            const confidence = Math.round(classification.confidence * 100);
            confidenceFill.style.width = `${confidence}%`;
            confidenceText.textContent = `${confidence}% confidence`;
        } else {
            confidenceFill.style.width = '100%';
            confidenceText.textContent = 'High confidence';
        }

        // Set appropriate icon based on category
        const iconMap = {
            'Data Science': 'fas fa-chart-line',
            'Web Designing': 'fas fa-paint-brush',
            'Java Developer': 'fab fa-java',
            'Python Developer': 'fab fa-python',
            'DevOps Engineer': 'fas fa-server',
            'Business Analyst': 'fas fa-chart-pie',
            'Testing': 'fas fa-bug',
            'Database': 'fas fa-database',
            'HR': 'fas fa-users',
            'Sales': 'fas fa-handshake',
            'default': 'fas fa-briefcase'
        };

        const iconClass = iconMap[classification.category] || iconMap.default;
        categoryIcon.innerHTML = `<i class="${iconClass}"></i>`;
    }

    displayRecommendations(recommendations) {
        const content = document.getElementById('recommendationsContent');
        
        // Convert markdown-like text to HTML
        let htmlContent = recommendations
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n\n/g, '</p><p>')
            .replace(/\n/g, '<br>');

        // Wrap in paragraph tags
        htmlContent = '<p>' + htmlContent + '</p>';

        // Convert numbered lists
        htmlContent = htmlContent.replace(/(\d+\.\s)/g, '<br><strong>$1</strong>');

        content.innerHTML = htmlContent;
    }

    displayJobs(jobs) {
        this.currentJobs = jobs;
        this.filteredJobs = [...jobs];

        // Update job count
        document.getElementById('jobsCount').textContent = `${jobs.length} jobs found`;

        // Populate filters
        this.populateFilters(jobs);

        // Display job cards
        this.renderJobCards(this.filteredJobs);
    }

    populateFilters(jobs) {
        const sourceFilter = document.getElementById('sourceFilter');
        const locationFilter = document.getElementById('locationFilter');

        // Get unique sources and locations
        const sources = [...new Set(jobs.map(job => job.source))];
        const locations = [...new Set(jobs.map(job => job.location))];

        // Populate source filter
        sourceFilter.innerHTML = '<option value="all">All Sources</option>';
        sources.forEach(source => {
            sourceFilter.innerHTML += `<option value="${source}">${source}</option>`;
        });

        // Populate location filter
        locationFilter.innerHTML = '<option value="all">All Locations</option>';
        locations.forEach(location => {
            locationFilter.innerHTML += `<option value="${location}">${location}</option>`;
        });
    }

    filterJobs() {
        const sourceFilter = document.getElementById('sourceFilter').value;
        const locationFilter = document.getElementById('locationFilter').value;

        this.filteredJobs = this.currentJobs.filter(job => {
            const sourceMatch = sourceFilter === 'all' || job.source === sourceFilter;
            const locationMatch = locationFilter === 'all' || job.location === locationFilter;
            return sourceMatch && locationMatch;
        });

        // Update count
        document.getElementById('jobsCount').textContent = `${this.filteredJobs.length} jobs found`;

        // Re-render job cards
        this.renderJobCards(this.filteredJobs);
    }

    renderJobCards(jobs) {
        const jobsGrid = document.getElementById('jobsGrid');
        jobsGrid.innerHTML = '';

        jobs.forEach((job, index) => {
            const jobCard = this.createJobCard(job, index);
            jobsGrid.appendChild(jobCard);
        });

        // Add animation delay to cards
        const cards = jobsGrid.querySelectorAll('.job-card');
        cards.forEach((card, index) => {
            card.style.animationDelay = `${index * 0.1}s`;
            card.classList.add('fade-in');
        });
    }

    createJobCard(job, index) {
        const card = document.createElement('div');
        card.className = 'job-card';
        card.addEventListener('click', () => this.showJobModal(job));

        card.innerHTML = `
            <div class="job-header">
                <h3 class="job-title">${this.truncateText(job.title, 60)}</h3>
                <p class="job-company">${job.company}</p>
            </div>
            <div class="job-meta">
                <span><i class="fas fa-map-marker-alt"></i> ${job.location}</span>
                <span><i class="fas fa-building"></i> ${job.source}</span>
            </div>
            <div class="job-description">
                ${this.truncateText(job.description, 150)}
            </div>
            <div class="job-footer">
                <span class="job-source">${job.source}</span>
                <button class="apply-btn-small" onclick="window.open('${job.url}', '_blank')">
                    <i class="fas fa-external-link-alt"></i> Apply
                </button>
            </div>
        `;

        return card;
    }

    showJobModal(job) {
        this.currentJobModal = job;
        const modal = document.getElementById('jobModal');

        // Populate modal content
        document.getElementById('modalJobTitle').textContent = job.title;
        document.getElementById('modalCompany').textContent = job.company;
        document.getElementById('modalLocation').textContent = job.location;
        document.getElementById('modalSource').textContent = job.source;
        document.getElementById('modalDescription').textContent = job.description;

        // Show modal
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden'; // Prevent background scrolling
    }

    handleModalClick(e) {
        const modal = document.getElementById('jobModal');
        if (e.target === modal) {
            this.closeJobModal();
        }
    }

    closeJobModal() {
        const modal = document.getElementById('jobModal');
        modal.style.display = 'none';
        document.body.style.overflow = 'auto'; // Restore scrolling
    }

    openJobLink() {
        if (this.currentJobModal && this.currentJobModal.url) {
            window.open(this.currentJobModal.url, '_blank');
        }
    }

    showError(message) {
        // Hide other sections
        document.getElementById('loadingSection').style.display = 'none';
        document.getElementById('resultsSection').style.display = 'none';
        
        // Show error section
        const errorSection = document.getElementById('errorSection');
        const errorMessage = document.getElementById('errorMessage');
        
        errorMessage.textContent = message;
        errorSection.style.display = 'block';
        
        // Reset submit button
        const submitBtn = document.getElementById('submitBtn');
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-search"></i> Analyze Resume & Find Jobs';
    }

    resetForm() {
        // Reset form
        document.getElementById('resumeForm').reset();
        
        // Reset upload area
        const uploadText = document.querySelector('.upload-text');
        uploadText.innerHTML = `
            <h3>Upload Your Resume</h3>
            <p>Drop your PDF file here or click to browse</p>
        `;
        
        // Hide sections
        document.getElementById('loadingSection').style.display = 'none';
        document.getElementById('resultsSection').style.display = 'none';
        document.getElementById('errorSection').style.display = 'none';
        
        // Reset submit button
        const submitBtn = document.getElementById('submitBtn');
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-search"></i> Analyze Resume & Find Jobs';
        
        // Scroll to top
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    truncateText(text, maxLength) {
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    }
}

// Global functions for HTML onclick handlers
function closeJobModal() {
    app.closeJobModal();
}

function openJobLink() {
    app.openJobLink();
}

function resetForm() {
    app.resetForm();
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    .fade-in {
        animation: fadeIn 0.6s ease forwards;
        opacity: 0;
        transform: translateY(20px);
    }

    @keyframes fadeIn {
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .job-card {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }

    .job-card:hover {
        transform: translateY(-8px) scale(1.02);
    }

    .upload-area {
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
    }

    .submit-btn {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }

    .submit-btn:hover {
        transform: translateY(-3px);
        box-shadow: 0 15px 35px rgba(102,126,234,0.4);
    }

    @media (prefers-reduced-motion: reduce) {
        *, ::before, ::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }
    }
`;
document.head.appendChild(style);

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new ResumeApp();
});

// Add some utility functions for better UX
window.addEventListener('beforeunload', (e) => {
    const fileInput = document.getElementById('fileInput');
    if (fileInput && fileInput.files.length > 0) {
        e.preventDefault();
        e.returnValue = 'You have an uploaded file. Are you sure you want to leave?';
    }
});

// Performance optimization: Lazy load job cards
function observeJobCards() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.job-card').forEach(card => {
        observer.observe(card);
    });
}