// Adds a copy button to every code block.
for (const block of document.querySelectorAll('pre')) {
  const code = block.querySelector('code');
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy';
  button.textContent = 'העתקה';
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'הועתק';
    } catch {
      getSelection().selectAllChildren(code);
      button.textContent = 'סומן, העתיקו ידנית';
    }
    setTimeout(() => { button.textContent = 'העתקה'; }, 2000);
  });
  block.append(button);
}
