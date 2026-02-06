// static/js/itinerary.js - Fixed with better error handling and budget amount parsing

const API_BASE = window.location.origin;

// Safe string replacement function
function safeReplace(str, searchValue, replaceValue) {
    if (typeof str !== 'string') {
        // Convert to string if not already
        str = String(str || '');
    }
    return str.replace(searchValue, replaceValue);
}

// Parse budget amount safely
function parseBudgetAmount(budgetAmount) {
    if (!budgetAmount) return { min: 0, max: 0, formatted: 'N/A' };
    
    try {
        // Handle if it's already a number
        if (typeof budgetAmount === 'number') {
            return {
                min: budgetAmount,
                max: budgetAmount,
                formatted: `$${budgetAmount}`
            };
        }
        
        // Handle if it's a string
        if (typeof budgetAmount === 'string') {
            // Remove any non-numeric characters except dash and decimal
            const cleanStr = budgetAmount.replace(/[^\d.-]/g, '');
            
            // Check if it's a range (contains dash)
            if (cleanStr.includes('-')) {
                const parts = cleanStr.split('-');
                const min = parseFloat(parts[0]) || 0;
                const max = parseFloat(parts[1]) || min;
                return {
                    min: min,
                    max: max,
                    formatted: budgetAmount.includes('USD') ? budgetAmount : `$${budgetAmount} USD`
                };
            } else {
                // Single value
                const amount = parseFloat(cleanStr) || 0;
                return {
                    min: amount,
                    max: amount,
                    formatted: budgetAmount.includes('USD') ? budgetAmount : `$${budgetAmount} USD`
                };
            }
        }
        
        // Default fallback
        return { min: 0, max: 0, formatted: 'N/A' };
    } catch (error) {
        console.error('Error parsing budget amount:', error, budgetAmount);
        return { min: 0, max: 0, formatted: 'N/A' };
    }
}

// Format currency safely
function formatCurrency(amount) {
    if (typeof amount === 'number') {
        return `$${amount.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
    }
    if (typeof amount === 'string') {
        // Check if it already has currency symbol
        if (amount.includes('$') || amount.includes('USD')) {
            return amount;
        }
        // Try to parse as number
        const num = parseFloat(amount);
        if (!isNaN(num)) {
            return `$${num.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
        }
    }
    return amount || 'N/A';
}

// Load itinerary data from API
async function loadItineraryData(sessionId, templateNum) {
    try {
        console.log(`Loading itinerary for session: ${sessionId}, template: ${templateNum}`);
        const response = await fetch(`${API_BASE}/api/get-itinerary/${sessionId}/${templateNum}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log('Itinerary data loaded successfully');
            console.log(`Days: ${data.itinerary.days.length}, Cities: ${data.itinerary.cities.length}`);
            
            // Parse and validate budget amounts
            if (data.itinerary && data.itinerary.stats) {
                const stats = data.itinerary.stats;
                if (stats.estimated_total_cost) {
                    stats.estimated_total_cost = formatCurrency(stats.estimated_total_cost);
                }
                if (stats.daily_average_cost) {
                    stats.daily_average_cost = formatCurrency(stats.daily_average_cost);
                }
                if (stats.per_person_cost) {
                    stats.per_person_cost = formatCurrency(stats.per_person_cost);
                }
            }
            
            // Parse day costs
            if (data.itinerary && data.itinerary.days) {
                data.itinerary.days.forEach(day => {
                    if (day.estimated_cost) {
                        day.estimated_cost = formatCurrency(day.estimated_cost);
                    }
                    if (day.cost_min && day.cost_max) {
                        day.cost_range = `$${day.cost_min}-$${day.cost_max}`;
                    }
                });
            }
            
            return data;
        } else {
            console.error('Failed to load itinerary:', data.error);
            throw new Error(data.error || 'Failed to load itinerary');
        }
    } catch (error) {
        console.error('Error loading itinerary:', error);
        throw error;
    }
}

// Switch template
function switchTemplate(templateNum) {
    const urlParams = new URLSearchParams(window.location.search);
    const sessionId = urlParams.get('session_id');
    if (sessionId) {
        window.location.href = `/template/${templateNum}?session_id=${sessionId}`;
    } else {
        window.location.href = `/template/${templateNum}`;
    }
}

// Share itinerary
function shareItinerary() {
    if (navigator.share) {
        navigator.share({
            title: 'My Sri Lanka Itinerary',
            text: 'Check out my personalized Sri Lanka travel plan!',
            url: window.location.href
        });
    } else if (navigator.clipboard) {
        navigator.clipboard.writeText(window.location.href);
        alert('Link copied to clipboard!');
    } else {
        prompt('Copy this link to share:', window.location.href);
    }
}

// Show error
function showError(message) {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.innerHTML = `
            <div class="text-center py-12">
                <i class="fas fa-exclamation-triangle text-4xl text-red-500 mb-4"></i>
                <h3 class="text-xl font-bold text-gray-800 mb-2">Error</h3>
                <p class="text-gray-600 mb-6">${message}</p>
                <button onclick="window.location.href='/'" class="px-6 py-3 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition">
                    Return to Home
                </button>
            </div>
        `;
    }
}

// Show loading
function showLoading(message = 'Loading itinerary...') {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.innerHTML = `
            <div class="text-center py-12">
                <div class="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-teal-500 mx-auto mb-4"></div>
                <p class="text-gray-600">${message}</p>
            </div>
        `;
    }
}

// Initialize template
async function initTemplate(templateNum) {
    const urlParams = new URLSearchParams(window.location.search);
    const sessionId = urlParams.get('session_id');
    
    if (!sessionId) {
        showError('No session ID found. Please start from the homepage.');
        return;
    }
    
    showLoading();
    
    try {
        const data = await loadItineraryData(sessionId, templateNum);
        if (typeof window.renderItinerary === 'function') {
            window.renderItinerary(data);
        } else {
            console.error('renderItinerary function not found');
            showError('Template rendering error');
        }
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'Failed to load itinerary. Please try again.');
    }
}

// Validate email input
function validateEmailInput(emailText) {
    if (!emailText || emailText.trim().length < 10) {
        return 'Please enter at least 10 characters of email content';
    }
    if (emailText.length > 10000) {
        return 'Email content is too long. Please keep it under 10,000 characters';
    }
    return null;
}

// Process email form
async function processEmailForm() {
    const emailText = document.getElementById('emailText').value;
    const error = validateEmailInput(emailText);
    
    if (error) {
        alert(error);
        return;
    }
    
    const submitBtn = document.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    
    try {
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i> Processing...';
        submitBtn.disabled = true;
        
        const formData = new FormData();
        formData.append('email_text', emailText);
        
        const response = await fetch('/api/process-email', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Show preview
            document.getElementById('emailInput').classList.add('hidden');
            document.getElementById('itineraryPreview').classList.remove('hidden');
            
            // Fill preview data
            document.getElementById('previewName').textContent = data.preview.name;
            document.getElementById('previewDuration').textContent = data.preview.duration;
            document.getElementById('previewBudget').textContent = data.preview.budget;
            document.getElementById('previewTravelers').textContent = data.preview.travelers;
            document.getElementById('previewInterests').textContent = data.preview.interests.join(', ');
            document.getElementById('previewDays').textContent = data.preview.days_count;
            document.getElementById('previewCities').textContent = data.preview.cities_count;
            
            // Format cost safely
            const costElement = document.getElementById('previewCost');
            if (costElement && data.preview.total_cost) {
                costElement.textContent = formatCurrency(data.preview.total_cost);
            }
            
            // Store session ID for template buttons
            const templateButtons = document.querySelectorAll('.template-btn');
            templateButtons.forEach(btn => {
                btn.onclick = () => {
                    window.location.href = `/template/${btn.dataset.template}?session_id=${data.session_id}`;
                };
            });
            
            // Store session ID globally for other functions
            window.currentSessionId = data.session_id;
            
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('An error occurred. Please try again.');
    } finally {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    }
}

// Add event listener for DOM ready
document.addEventListener('DOMContentLoaded', function() {
    // Add event listener for email processing form
    const emailForm = document.getElementById('emailForm');
    if (emailForm) {
        emailForm.addEventListener('submit', function(e) {
            e.preventDefault();
            processEmailForm();
        });
    }
    
    // Parse URL parameters
    const urlParams = new URLSearchParams(window.location.search);
    const sessionId = urlParams.get('session_id');
    const templateNum = urlParams.get('template');
    
    // Auto-initialize template if session ID is present
    if (sessionId && templateNum) {
        initTemplate(parseInt(templateNum));
    }
});

// Export functions to global scope
window.loadItineraryData = loadItineraryData;
window.switchTemplate = switchTemplate;
window.shareItinerary = shareItinerary;
window.showError = showError;
window.showLoading = showLoading;
window.initTemplate = initTemplate;
window.validateEmailInput = validateEmailInput;
window.processEmailForm = processEmailForm;
window.formatCurrency = formatCurrency;
window.parseBudgetAmount = parseBudgetAmount;
window.safeReplace = safeReplace;