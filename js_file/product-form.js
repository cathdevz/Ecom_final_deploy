// Product Form JavaScript
$(document).ready(function() {
    // Initialize tooltips
    $('[data-bs-toggle="tooltip"]').tooltip();

    // Initialize color selector
    initColorSelector();
    
    // Initialize size quantity toggles
    initSizeQuantityToggles();
    
    // Handle image preview
    handleImagePreview();
    
    // Form submission
    $('#productForm').on('submit', function(e) {
        // Validate form
        if (!validateForm()) {
            e.preventDefault();
        }
    });
});

// Color Selector
function initColorSelector() {
    // Add new color input
    $('#addColor').on('click', function() {
        const newColorInput = `
            <div class="color-input-group">
                <input type="text" class="color-name-input form-control" name="color_names[]" placeholder="Color name (e.g., Red, Blue)" required>
                <div class="color-input-wrapper">
                    <div class="color-preview" style="background-color: #000000;"></div>
                    <input type="color" class="color-input" name="color_codes[]" value="#000000" title="Choose color">
                </div>
                <button type="button" class="remove-color-btn">
                    <i class="bi bi-trash"></i>
                </button>
            </div>
        `;
        
        $('#colorInputs').append(newColorInput);
        updateSelectedColors();
    });
    
    // Remove color input
    $(document).on('click', '.remove-color-btn', function() {
        if ($('.color-input-group').length > 1) {
            $(this).closest('.color-input-group').remove();
            updateSelectedColors();
        }
    });
    
    // Update color preview
    $(document).on('input', '.color-input', function() {
        const color = $(this).val();
        $(this).siblings('.color-preview').css('background-color', color);
        updateSelectedColors();
    });
    
    // Initialize with one color input if none exists
    if ($('.color-input-group').length === 0) {
        $('#addColor').trigger('click');
    }
    
    // Initial update of selected colors
    updateSelectedColors();
}

// Update the selected colors display
function updateSelectedColors() {
    const selectedColors = [];
    
    $('.color-input-group').each(function() {
        const name = $(this).find('.color-name-input').val().trim() || 'Unnamed Color';
        const color = $(this).find('.color-input').val();
        
        if (color) {
            selectedColors.push({ name, color });
        }
    });
    
    const container = $('#selectedColors');
    container.empty();
    
    selectedColors.forEach(item => {
        container.append(`
            <div class="color-chip">
                <span class="color-chip-preview" style="background-color: ${item.color}"></span>
                <span>${item.name}</span>
            </div>
        `);
    });
    
    // Toggle remove button for first color
    $('.color-input-group .remove-color-btn').prop('disabled', $('.color-input-group').length <= 1);
}

// Size Quantity Toggles
function initSizeQuantityToggles() {
    // Toggle quantity input when size is selected/deselected
    $(document).on('change', '.size-checkbox', function() {
        const quantityInput = $(this).siblings('.size-quantity');
        if ($(this).is(':checked')) {
            quantityInput.removeClass('d-none').prop('disabled', false).prop('required', true);
        } else {
            quantityInput.addClass('d-none').prop('disabled', true).prop('required', false).val('');
        }
    });
}

// Image Preview
function handleImagePreview() {
    // Handle image preview for new images
    $('input[type="file"]').on('change', function() {
        const files = this.files;
        const preview = $('#imagePreview');
        const existingCount = preview.children().length;
        const maxFiles = 5 - existingCount;
        
        if (files.length > maxFiles) {
            alert(`You can only upload up to ${maxFiles} more images.`);
            this.value = '';
            return;
        }
        
        for (let i = 0; i < files.length; i++) {
            const file = files[i];
            if (!file.type.match('image.*')) continue;
            
            const reader = new FileReader();
            reader.onload = function(e) {
                preview.append(`
                    <div class="preview-container">
                        <img src="${e.target.result}" class="preview-image">
                        <span class="remove-image">&times;</span>
                    </div>
                `);
            };
            reader.readAsDataURL(file);
        }
    });
    
    // Handle removal of existing images
    $(document).on('click', '.remove-image', function() {
        if (confirm('Are you sure you want to remove this image?')) {
            // If it's an existing image, add a hidden input to mark it for deletion
            const imageId = $(this).data('image-id');
            if (imageId) {
                $('<input>').attr({
                    type: 'hidden',
                    name: 'removed_images',
                    value: imageId
                }).appendTo('#productForm');
            }
            
            // Remove the preview
            $(this).parent().remove();
        }
    });
}

// Form validation
function validateForm() {
    let isValid = true;
    const errors = [];
    
    // Check if at least one size is selected
    if ($('.size-checkbox:checked').length === 0) {
        errors.push('Please select at least one size');
        isValid = false;
    }
    
    // Check if at least one color is added
    if ($('.color-input-group').length === 0) {
        errors.push('Please add at least one color');
        isValid = false;
    }
    
    // Check if at least one image is selected or exists
    const existingImages = $('.preview-container').length;
    const newImages = $('input[type="file"]')[0].files.length;
    
    if (existingImages === 0 && newImages === 0) {
        errors.push('Please add at least one image');
        isValid = false;
    }
    
    // Display errors if any
    if (errors.length > 0) {
        alert('Please fix the following errors:\n\n' + errors.join('\n'));
    }
    
    return isValid;
}
