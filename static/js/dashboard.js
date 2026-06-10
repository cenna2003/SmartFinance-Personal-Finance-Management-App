function readJsonScript(id) {
    const element = document.getElementById(id);
    if (!element) {
        return null;
    }

    try {
        return JSON.parse(element.textContent);
    } catch (error) {
        console.error(`Failed to parse JSON script: ${id}`, error);
        return null;
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const incomeExpenseData = readJsonScript('incomeExpenseChartData');
    const expenseCategoryData = readJsonScript('expenseCategoryChartData');

    const incomeExpenseCtx = document.getElementById('incomeExpenseChart')?.getContext('2d');
    if (incomeExpenseCtx && incomeExpenseData) {
        new Chart(incomeExpenseCtx, {
            type: 'line',
            data: {
                labels: incomeExpenseData.labels,
                datasets: [
                    {
                        label: 'Income',
                        data: incomeExpenseData.income,
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.14)',
                        fill: true,
                        tension: 0.38,
                        borderWidth: 3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        pointBackgroundColor: '#ffffff',
                        pointBorderColor: '#10b981',
                        pointBorderWidth: 2
                    },
                    {
                        label: 'Expenses',
                        data: incomeExpenseData.expenses,
                        borderColor: '#ef4444',
                        backgroundColor: 'rgba(239, 68, 68, 0.08)',
                        fill: true,
                        tension: 0.38,
                        borderWidth: 3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        pointBackgroundColor: '#ffffff',
                        pointBorderColor: '#ef4444',
                        pointBorderWidth: 2
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            usePointStyle: true,
                            boxWidth: 10,
                            padding: 22,
                            color: '#475569',
                            font: {
                                family: 'Plus Jakarta Sans'
                            }
                        }
                    },
                    tooltip: {
                        backgroundColor: '#0f172a',
                        titleColor: '#f8fafc',
                        bodyColor: '#e2e8f0',
                        padding: 12,
                        displayColors: true
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            color: '#64748b',
                            maxTicksLimit: 8
                        }
                    },
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(148, 163, 184, 0.18)'
                        },
                        ticks: {
                            color: '#64748b'
                        }
                    }
                }
            }
        });
    }

    const expenseCtx = document.getElementById('expenseChart')?.getContext('2d');
    if (expenseCtx && expenseCategoryData) {
        new Chart(expenseCtx, {
            type: 'doughnut',
            data: {
                labels: expenseCategoryData.labels,
                datasets: [{
                    data: expenseCategoryData.data,
                    backgroundColor: [
                        '#f59e0b',
                        '#3b82f6',
                        '#ef4444',
                        '#8b5cf6',
                        '#10b981',
                        '#64748b'
                    ],
                    borderWidth: 0,
                    hoverOffset: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '64%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            usePointStyle: true,
                            boxWidth: 10,
                            padding: 18,
                            color: '#475569',
                            font: {
                                family: 'Plus Jakarta Sans'
                            }
                        }
                    },
                    tooltip: {
                        backgroundColor: '#0f172a',
                        titleColor: '#f8fafc',
                        bodyColor: '#e2e8f0',
                        padding: 12
                    }
                }
            }
        });
    }
    
    const counters = document.querySelectorAll('.stat-counter');
    counters.forEach(counter => {
        const updateCounter = () => {
            const target = +counter.getAttribute('data-target');
            const count = +counter.innerText.replace('%', '');
            const increment = target / 200;
            
            if (count < target) {
                const nextValue = Math.ceil(count + increment);
                counter.innerText = counter.innerText.includes('%') ? `${nextValue}%` : nextValue;
                setTimeout(updateCounter, 10);
            } else {
                counter.innerText = counter.innerText.includes('%') ? `${target}%` : target;
            }
        };
        updateCounter();
    });
    
    const sidebarToggle = document.querySelector('.app-sidebar-toggle');
    const sidebar = document.querySelector('.app-sidebar');
    
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('show');
            document.body.classList.toggle('app-sidebar-open');
        });
    }
    
    document.addEventListener('click', (e) => {
        if (
            window.innerWidth < 992 &&
            sidebar &&
            sidebarToggle &&
            !sidebar.contains(e.target) &&
            !sidebarToggle.contains(e.target)
        ) {
            sidebar.classList.remove('show');
            document.body.classList.remove('app-sidebar-open');
        }
    });
    
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
});
