(function () {
    const sidebar = document.getElementById('sidebar');
    const menuButton = document.getElementById('menuButton');
    if (menuButton && sidebar) {
        menuButton.addEventListener('click', () => sidebar.classList.toggle('open'));
    }

    document.querySelectorAll('form[data-confirm]').forEach((form) => {
        form.addEventListener('submit', (event) => {
            const message = form.getAttribute('data-confirm') || 'Are you sure?';
            if (!window.confirm(message)) event.preventDefault();
        });
    });

    const dock = document.getElementById('assistantDock');
    const toggle = document.getElementById('assistantToggle');
    const close = document.getElementById('assistantClose');
    if (toggle && dock) toggle.addEventListener('click', () => dock.classList.toggle('open'));
    if (close && dock) close.addEventListener('click', () => dock.classList.remove('open'));

    function setupAssistant(formId, inputId, messagesId) {
        const form = document.getElementById(formId);
        const input = document.getElementById(inputId);
        const messages = document.getElementById(messagesId);
        if (!form || !input || !messages) return;

        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const text = input.value.trim();
            if (!text) return;
            addBubble(messages, text, 'user-bubble');
            input.value = '';
            const thinking = addBubble(messages, 'Thinking...', 'bot-bubble');
            try {
                const data = new FormData(form);
                data.set('message', text);
                const response = await fetch(form.action, {
                    method: 'POST',
                    body: data,
                    credentials: 'same-origin',
                    headers: { 'X-Requested-With': 'XMLHttpRequest' }
                });
                const json = await response.json();
                thinking.textContent = json.answer || 'No answer returned.';
            } catch (error) {
                thinking.textContent = 'Assistant failed to respond. Check your server logs and OpenRouter configuration.';
            }
            messages.scrollTop = messages.scrollHeight;
        });
    }

    function addBubble(container, text, className) {
        const bubble = document.createElement('div');
        bubble.className = className;
        bubble.textContent = text;
        container.appendChild(bubble);
        container.scrollTop = container.scrollHeight;
        return bubble;
    }

    document.querySelectorAll('.demo-login').forEach((button) => {
        button.addEventListener('click', () => {
            const email = document.getElementById('email');
            const password = document.getElementById('password');
            if (email) email.value = button.dataset.email || "";
            if (password) password.value = button.dataset.password || "";
        });
    });

    setupAssistant('assistantForm', 'assistantInput', 'assistantMessages');
    setupAssistant('pageAssistantForm', 'pageAssistantInput', 'pageAssistantMessages');
})();
