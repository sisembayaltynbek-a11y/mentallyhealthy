document.querySelectorAll('[data-print]').forEach((button) => {
    button.addEventListener('click', () => window.print());
});

if (document.querySelector('[data-print-on-load]')) {
    window.addEventListener('load', () => window.print(), { once: true });
}

const breathingPractice = document.querySelector('[data-breathing-practice]');

if (breathingPractice) {
    const breathingOrb = breathingPractice.querySelector('[data-breathing-orb]');
    const visualLabel = breathingPractice.querySelector('[data-breathing-visual-label]');
    const countdown = breathingPractice.querySelector('[data-breathing-countdown]');
    const instruction = breathingPractice.querySelector('[data-breathing-instruction]');
    const progress = breathingPractice.querySelector('[data-breathing-progress]');
    const startButton = breathingPractice.querySelector('[data-breathing-start]');
    const stopButton = breathingPractice.querySelector('[data-breathing-stop]');
    const rounds = 5;
    const phases = [
        {
            label: 'Дем ал',
            instruction: 'Демді жай ішке ал — 4 секунд.',
            seconds: 4,
            className: 'is-inhaling',
        },
        {
            label: 'Дем шығар',
            instruction: 'Демді жай шығар — 6 секунд.',
            seconds: 6,
            className: 'is-exhaling',
        },
    ];
    let currentRound = 1;
    let currentPhase = 0;
    let countdownTimer;

    const finishPractice = (completed = false) => {
        window.clearTimeout(countdownTimer);
        breathingOrb.classList.remove('is-inhaling', 'is-exhaling');
        visualLabel.textContent = 'Дайын';
        countdown.textContent = '';
        instruction.textContent = completed
            ? 'Жаттығу аяқталды. Қаласаң қайта бастай аласың.'
            : 'Жаттығу тоқтатылды. Қалыпты тынысыңа орал.';
        progress.textContent = completed
            ? `${rounds} айналым аяқталды`
            : `Аяқталған айналым: ${currentRound - 1} / ${rounds}`;
        startButton.disabled = false;
        stopButton.disabled = true;
    };

    const runPhase = () => {
        const phase = phases[currentPhase];
        visualLabel.textContent = phase.label;
        instruction.textContent = phase.instruction;
        progress.textContent = `Айналым ${currentRound} / ${rounds}`;
        breathingOrb.classList.toggle('is-inhaling', phase.className === 'is-inhaling');
        breathingOrb.classList.toggle('is-exhaling', phase.className === 'is-exhaling');

        let secondsRemaining = phase.seconds;
        const updateCountdown = () => {
            countdown.textContent = String(secondsRemaining);
            if (secondsRemaining > 1) {
                secondsRemaining -= 1;
                countdownTimer = window.setTimeout(updateCountdown, 1000);
                return;
            }

            countdownTimer = window.setTimeout(() => {
                if (currentPhase === 0) {
                    currentPhase = 1;
                } else {
                    currentRound += 1;
                    if (currentRound > rounds) {
                        finishPractice(true);
                        return;
                    }
                    currentPhase = 0;
                }
                runPhase();
            }, 1000);
        };
        updateCountdown();
    };

    startButton.addEventListener('click', () => {
        currentRound = 1;
        currentPhase = 0;
        startButton.disabled = true;
        stopButton.disabled = false;
        runPhase();
    });

    stopButton.addEventListener('click', () => finishPractice());
}

const mobileMenuToggle = document.querySelector('[data-mobile-menu-toggle]');
const siteNavigation = document.querySelector('#site-navigation');

if (mobileMenuToggle && siteNavigation) {
    siteNavigation.classList.add('site-nav--collapsible');
    mobileMenuToggle.hidden = false;

    const setMenuOpen = (isOpen, restoreFocus = false) => {
        mobileMenuToggle.setAttribute('aria-expanded', String(isOpen));
        mobileMenuToggle.setAttribute(
            'aria-label',
            isOpen ? 'Мәзірді жабу' : 'Мәзірді ашу',
        );
        siteNavigation.classList.toggle('is-open', isOpen);
        if (restoreFocus) {
            mobileMenuToggle.focus();
        }
    };

    mobileMenuToggle.addEventListener('click', () => {
        setMenuOpen(mobileMenuToggle.getAttribute('aria-expanded') !== 'true');
    });

    document.addEventListener('click', (event) => {
        if (
            mobileMenuToggle.getAttribute('aria-expanded') === 'true'
            && !mobileMenuToggle.contains(event.target)
            && !siteNavigation.contains(event.target)
        ) {
            setMenuOpen(false);
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && mobileMenuToggle.getAttribute('aria-expanded') === 'true') {
            setMenuOpen(false, true);
        }
    });

    window.matchMedia('(min-width: 601px)').addEventListener('change', (event) => {
        if (event.matches) {
            setMenuOpen(false);
        }
    });
}

const profilePreview = document.querySelector('[data-profile-preview]');
const profileForm = document.querySelector('[data-profile-form]');

if (profilePreview && profileForm) {
    const avatarIcons = {
        leaf: '❧',
        flower: '✿',
        sun: '☼',
        moon: '☾',
        wave: '≈',
        star: '✦',
    };
    const choices = {
        accent: ['forest', 'ocean', 'plum', 'sunset'],
        avatar: ['leaf', 'flower', 'sun', 'moon', 'wave', 'star'],
        banner: ['meadow', 'sunrise', 'ocean', 'lavender'],
        frame: ['none', 'leaf', 'gold', 'starlight'],
    };
    const updateClass = (element, prefix, value, availableChoices) => {
        if (!element || !availableChoices.includes(value)) {
            return;
        }
        availableChoices.forEach((choice) => {
            element.classList.remove(`${prefix}${choice}`);
        });
        element.classList.add(`${prefix}${value}`);
    };
    const profileName = profilePreview.querySelector('[data-profile-name]');
    const profileHandle = profilePreview.querySelector('[data-profile-handle]');
    const profilePronouns = profilePreview.querySelector('[data-profile-pronouns]');
    const profileBio = profilePreview.querySelector('[data-profile-bio]');
    const profileLocation = profilePreview.querySelector('[data-profile-location]');
    const profileInterests = profilePreview.querySelector('[data-profile-interests]');
    const profileAvatar = profilePreview.querySelector('[data-profile-avatar]');
    const profileFrame = profilePreview.querySelector('[data-profile-frame]');
    const profileBanner = profilePreview.querySelector('[data-profile-banner]');
    const displayNameInput = profileForm.elements.namedItem('display_name');
    const handleInput = profileForm.elements.namedItem('handle');
    const pronounsInput = profileForm.elements.namedItem('pronouns');
    const bioInput = profileForm.elements.namedItem('bio');
    const locationInput = profileForm.elements.namedItem('location');
    const interestsInput = profileForm.elements.namedItem('interests');

    const updateProfilePreview = () => {
        const selectedAvatar = profileForm.querySelector('input[name="avatar"]:checked');
        if (selectedAvatar && avatarIcons[selectedAvatar.value]) {
            updateClass(
                profileAvatar,
                'profile-avatar-',
                selectedAvatar.value,
                choices.avatar,
            );
            profileAvatar.textContent = avatarIcons[selectedAvatar.value];
        }
        updateClass(
            profilePreview,
            'profile-theme-',
            profileForm.elements.namedItem('accent').value,
            choices.accent,
        );
        updateClass(
            profileFrame,
            'profile-frame-',
            profileForm.elements.namedItem('frame').value,
            choices.frame,
        );
        updateClass(
            profileBanner,
            'profile-banner-',
            profileForm.elements.namedItem('banner').value,
            choices.banner,
        );

        profileName.textContent =
            displayNameInput.value.trim() || profilePreview.dataset.defaultName;
        profileHandle.textContent = `@${handleInput.value.trim().replace(/^@/, '')}`;
        profilePronouns.textContent = pronounsInput.value.trim()
            ? ` · ${pronounsInput.value.trim()}`
            : '';
        profileBio.textContent = bioInput.value.trim() || 'Өзің туралы қысқаша жаз.';
        profileLocation.textContent = locationInput.value.trim();
        profileLocation.hidden = !locationInput.value.trim();

        while (profileInterests.firstChild) {
            profileInterests.removeChild(profileInterests.firstChild);
        }
        interestsInput.value
            .replace(/\n/g, ',')
            .split(',')
            .map((interest) => interest.trim().replace(/^#/, ''))
            .filter(Boolean)
            .slice(0, 10)
            .forEach((interest) => {
                const tag = document.createElement('li');
                tag.textContent = interest;
                profileInterests.appendChild(tag);
            });
        profileInterests.hidden = !profileInterests.children.length;
    };

    profileForm.addEventListener('input', updateProfilePreview);
    profileForm.addEventListener('change', updateProfilePreview);
    updateProfilePreview();
}