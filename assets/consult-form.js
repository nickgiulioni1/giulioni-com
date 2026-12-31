for (const form of document.querySelectorAll('.consult-form')) {
  const email = form.elements.email;
  const phone = form.elements.phone;

  form.addEventListener('input', (event) => {
    if (event.target === email || event.target === phone) {
      email.setCustomValidity('');
      phone.setCustomValidity('');
    }
  });

  form.addEventListener('submit', (event) => {
    const phoneNumber = phone.value.trim();
    if (!email.value.trim() && !phoneNumber) {
      event.preventDefault();
      email.setCustomValidity('Enter a phone number or email address.');
      email.reportValidity();
    } else if (phoneNumber && (!/^[+()\d\s.\-]+$/.test(phoneNumber) || !/^\d{10,11}$/.test(phoneNumber.replace(/\D/g, '')))) {
      event.preventDefault();
      phone.setCustomValidity('Enter a phone number with 10 or 11 digits.');
      phone.reportValidity();
    }
  });
}
