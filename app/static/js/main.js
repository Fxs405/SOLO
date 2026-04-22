document.addEventListener('DOMContentLoaded', function() {
    initializeTooltips();
    initializeUploadAreas();
    initializeProgressBars();
});

function initializeTooltips() {
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

function initializeUploadAreas() {
    var uploadAreas = document.querySelectorAll('.upload-area');
    
    uploadAreas.forEach(function(area) {
        var fileInput = area.querySelector('input[type="file"]');
        
        area.addEventListener('click', function() {
            fileInput.click();
        });
        
        area.addEventListener('dragover', function(e) {
            e.preventDefault();
            area.classList.add('dragover');
        });
        
        area.addEventListener('dragleave', function(e) {
            e.preventDefault();
            area.classList.remove('dragover');
        });
        
        area.addEventListener('drop', function(e) {
            e.preventDefault();
            area.classList.remove('dragover');
            
            if (e.dataTransfer.files.length) {
                fileInput.files = e.dataTransfer.files;
                updateUploadPreview(area, e.dataTransfer.files[0]);
            }
        });
        
        if (fileInput) {
            fileInput.addEventListener('change', function() {
                if (this.files.length) {
                    updateUploadPreview(area, this.files[0]);
                }
            });
        }
    });
}

function updateUploadPreview(area, file) {
    var preview = area.querySelector('.upload-preview');
    if (preview) {
        var fileInfo = `
            <div class="alert alert-info mb-0">
                <i class="bi bi-file-earmark-text me-2"></i>
                <strong>${file.name}</strong>
                <span class="text-muted ms-2">(${formatFileSize(file.size)})</span>
            </div>
        `;
        preview.innerHTML = fileInfo;
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    var k = 1024;
    var sizes = ['Bytes', 'KB', 'MB', 'GB'];
    var i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function initializeProgressBars() {
    var progressBars = document.querySelectorAll('.progress-bar[data-task-id]');
    
    progressBars.forEach(function(bar) {
        var taskId = bar.dataset.taskId;
        pollProgress(taskId, bar);
    });
}

function pollProgress(taskId, bar) {
    var interval = setInterval(function() {
        fetch('/api/progress/' + taskId)
            .then(response => response.json())
            .then(data => {
                if (data.progress !== undefined) {
                    bar.style.width = data.progress + '%';
                    bar.textContent = data.progress + '%';
                    
                    if (data.progress >= 100 || data.status === 'completed') {
                        clearInterval(interval);
                        bar.classList.add('bg-success');
                    } else if (data.status === 'error') {
                        clearInterval(interval);
                        bar.classList.add('bg-danger');
                    }
                }
            })
            .catch(error => {
                console.error('进度轮询失败:', error);
                clearInterval(interval);
            });
    }, 2000);
}

function updateTaskStatus(taskId, statusElement) {
    fetch('/api/task/' + taskId + '/status')
        .then(response => response.json())
        .then(data => {
            if (data.status) {
                statusElement.textContent = getStatusText(data.status);
                statusElement.className = getStatusBadgeClass(data.status);
            }
        })
        .catch(error => {
            console.error('状态更新失败:', error);
        });
}

function getStatusText(status) {
    var statusMap = {
        'pending': '待处理',
        'running': '处理中',
        'completed': '已完成',
        'error': '错误',
        'uploaded': '已上传',
        'processing': '处理中'
    };
    return statusMap[status] || status;
}

function getStatusBadgeClass(status) {
    var classMap = {
        'pending': 'badge bg-secondary',
        'running': 'badge bg-warning',
        'completed': 'badge bg-success',
        'error': 'badge bg-danger',
        'uploaded': 'badge bg-secondary',
        'processing': 'badge bg-info'
    };
    return classMap[status] || 'badge bg-secondary';
}

function showNotification(message, type = 'info') {
    var toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.id = 'toast-container';
        toastContainer.className = 'position-fixed bottom-0 end-0 p-3';
        toastContainer.style.zIndex = '11';
        document.body.appendChild(toastContainer);
    }
    
    var toastId = 'toast-' + Date.now();
    var bgClass = {
        'success': 'bg-success',
        'error': 'bg-danger',
        'warning': 'bg-warning',
        'info': 'bg-info'
    }[type] || 'bg-info';
    
    var toastHTML = `
        <div id="${toastId}" class="toast ${bgClass} text-white" role="alert">
            <div class="toast-body">
                ${message}
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHTML);
    
    var toastElement = document.getElementById(toastId);
    var toast = new bootstrap.Toast(toastElement, { delay: 5000 });
    toast.show();
    
    toastElement.addEventListener('hidden.bs.toast', function() {
        toastElement.remove();
    });
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showNotification('已复制到剪贴板', 'success');
    }).catch(function() {
        showNotification('复制失败', 'error');
    });
}

function confirmAction(message, callback) {
    if (confirm(message)) {
        if (typeof callback === 'function') {
            callback();
        }
        return true;
    }
    return false;
}

function downloadFile(url, filename) {
    var link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function refreshPage(delay = 0) {
    setTimeout(function() {
        window.location.reload();
    }, delay);
}
