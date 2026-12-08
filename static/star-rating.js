// File: star-rating.js
// Author: Matthew Hepburn (mhepburn@bu.edu), 12/8/2026
// Description: turns the review form's rating dropdown into clickable stars.
// Hovering fills the stars up to the half star under the mouse, and clicking
// saves that value into the (hidden) dropdown so the form submits it as usual.

document.addEventListener('DOMContentLoaded', () => {
    const select = document.querySelector('select[name="rating"]');
    if (!select) {
        return;
    }

    // same markup as the album page stars: grey stars with yellow stars on top
    const stars = document.createElement('span');
    stars.className = 'stars star-input';
    stars.tabIndex = 0; // lets keyboard users focus it and use the arrow keys
    stars.setAttribute('role', 'slider');
    stars.setAttribute('aria-label', 'Rating');
    stars.setAttribute('aria-valuemin', '0.5');
    stars.setAttribute('aria-valuemax', '5');
    stars.innerHTML = '<span class="stars-empty">★★★★★</span>'
                    + '<span class="stars-full">★★★★★</span>';
    const fill = stars.querySelector('.stars-full');

    const readout = document.createElement('span');
    readout.className = 'star-readout';

    // ratings are stored 1-10, where each point is half a star
    function savedRating() {
        return parseInt(select.value) || 0;
    }

    // draw the stars filled to a rating without saving it
    function show(rating) {
        fill.style.width = (rating * 10) + '%';
        const count = rating / 2;
        readout.textContent = rating ? `${count} star${count === 1 ? '' : 's'}` : 'Not rated yet';
    }

    // save a rating into the dropdown and draw it
    function save(rating) {
        rating = Math.min(10, Math.max(1, rating));
        select.value = rating;
        stars.setAttribute('aria-valuenow', rating / 2);
        show(rating);
    }

    // which half star is under the mouse (1 = left half of the first star)
    function ratingAt(mouseX) {
        const box = stars.getBoundingClientRect();
        const fraction = (mouseX - box.left) / box.width;
        return Math.min(10, Math.max(1, Math.ceil(fraction * 10)));
    }

    stars.addEventListener('mousemove', (event) => show(ratingAt(event.clientX)));
    stars.addEventListener('mouseleave', () => show(savedRating()));
    stars.addEventListener('click', (event) => save(ratingAt(event.clientX)));

    stars.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowRight' || event.key === 'ArrowUp') {
            save(savedRating() + 1);
            event.preventDefault();
        } else if (event.key === 'ArrowLeft' || event.key === 'ArrowDown') {
            save(savedRating() - 1);
            event.preventDefault();
        }
    });

    // hide the dropdown but keep it in the form so its value still gets posted.
    // drop "required" so a missing rating shows Django's error instead of the
    // browser trying to point at a hidden field.
    select.hidden = true;
    select.required = false;

    const wrapper = document.createElement('div');
    wrapper.className = 'star-input-row';
    wrapper.append(stars);

    wrapper.append(readout);

    // swap the "liked" checkbox for a heart button (with a word saying if it's
    // liked) to the right of the star text. clicking it ticks/unticks the hidden
    // checkbox, which still gets posted.
    const liked = document.querySelector('input[name="liked"]');
    if (liked) {
        const heart = document.createElement('button');
        heart.type = 'button'; // so clicking it doesn't submit the form
        heart.className = 'heart-input';
        heart.innerHTML = '<span class="heart-icon">♥</span><span class="heart-word"></span>';
        heart.setAttribute('aria-label', 'Liked'); // aria-pressed says if it's on
        const word = heart.querySelector('.heart-word');

        function showLiked() {
            heart.classList.toggle('is-liked', liked.checked);
            heart.setAttribute('aria-pressed', liked.checked);
            word.textContent = liked.checked ? 'Liked' : 'Not liked';
        }

        heart.addEventListener('click', () => {
            liked.checked = !liked.checked;
            showLiked();
        });

        // style.display instead of .hidden since the css gives labels display: block
        liked.style.display = 'none';
        const likedLabel = document.querySelector(`label[for="${liked.id}"]`);
        if (likedLabel) {
            likedLabel.style.display = 'none';
        }

        wrapper.append(heart);
        showLiked(); // the update page starts liked if the review was
    }

    select.after(wrapper);

    if (savedRating()) {
        save(savedRating()); // the update page starts with the old rating
    } else {
        show(0);
    }
});
