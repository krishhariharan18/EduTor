document.addEventListener('DOMContentLoaded', () => {
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });

    // Handle student register logic to show roll number
    const roleSelect = document.getElementById('role');
    const rollGroup = document.getElementById('roll_no_group');
    if (roleSelect && rollGroup) {
        roleSelect.addEventListener('change', (e) => {
            if (e.target.value === 'student') {
                rollGroup.style.display = 'block';
            } else {
                rollGroup.style.display = 'none';
            }
        });
        // initial trigger
        if(roleSelect.value === 'student'){
            rollGroup.style.display = 'block';
        } else {
            rollGroup.style.display = 'none';
        }
    }
});

function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active', 'border-b-2', 'border-indigo-500', 'text-indigo-400'));
    
    document.getElementById(tabId).classList.remove('hidden');
    document.querySelector(`[onclick="switchTab('${tabId}')"]`).classList.add('active', 'border-b-2', 'border-indigo-500', 'text-indigo-400');
}
