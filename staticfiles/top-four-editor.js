// File: top-four-editor.js
// Author: Matthew Hepburn (mhepburn@bu.edu), 12/8/2026
// Description: the top four picker on the update profile page. Draws the four
// slots as album covers (or empty "+" placeholders), opens a search popup when
// a slot is clicked, and lets filled slots be dragged (or moved with the arrow
// keys) to rearrange them. Each slot holds a hidden "top_four" input with a
// deezer album id, so the form posts the four ids in slot order.

document.addEventListener('DOMContentLoaded', () => {
    const list = document.querySelector('.top-four-slots');
    const dialog = document.querySelector('.album-picker');
    if (!list || !dialog) {
        return;
    }

    const searchUrl = list.dataset.searchUrl;
    const input = dialog.querySelector('.album-picker-input');
    const status = dialog.querySelector('.album-picker-status');
    const results = dialog.querySelector('.album-picker-results');
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let pickingSlot = null; // the slot the search popup will fill
    let dragged = null;     // the slot being dragged
    let animating = false;  // true while the other slots slide out of the way

    function allSlots() {
        return [...list.children];
    }

    // the album saved on a slot's data- attributes, or null if it's empty
    function albumOf(slot) {
        if (!slot.dataset.id) {
            return null;
        }
        return {
            id: slot.dataset.id,
            title: slot.dataset.title || '',
            artist: slot.dataset.artist || '',
            cover: slot.dataset.cover || '',
        };
    }

    // redraw a slot from its data- attributes
    function render(slot) {
        const album = albumOf(slot);
        const hidden = slot.querySelector('input[name="top_four"]');
        hidden.value = album ? album.id : '';

        // the clickable square: a cover, or a "+" when the slot is empty
        const art = document.createElement('div');
        art.className = 'slot-art';
        art.tabIndex = 0;
        art.setAttribute('role', 'button');

        const caption = document.createElement('p');
        caption.className = 'slot-title';

        slot.replaceChildren(hidden, art);
        slot.classList.toggle('is-filled', Boolean(album));
        slot.draggable = Boolean(album);

        if (album) {
            if (album.cover) {
                const img = document.createElement('img');
                img.src = album.cover;
                img.alt = '';
                img.draggable = false; // drag the whole slot, not just the picture
                art.append(img);
            } else {
                art.classList.add('no-cover');
                art.textContent = album.title;
            }

            const remove = document.createElement('button');
            remove.type = 'button'; // so clicking it doesn't submit the form
            remove.className = 'slot-remove';
            remove.textContent = '×';
            remove.setAttribute('aria-label', `Remove ${album.title}`);

            caption.textContent = album.title;
            slot.title = album.artist ? `${album.title} by ${album.artist}` : album.title;
            slot.append(remove);
        } else {
            const plus = document.createElement('span');
            plus.className = 'slot-plus';
            plus.textContent = '+';
            plus.setAttribute('aria-hidden', 'true');
            art.append(plus);
            slot.removeAttribute('title');
        }

        slot.append(caption);
    }

    // screen reader labels say which slot is which, so redo them after any change
    function relabel() {
        allSlots().forEach((slot, index) => {
            const album = albumOf(slot);
            const art = slot.querySelector('.slot-art');
            if (album) {
                art.setAttribute('aria-label',
                    `Slot ${index + 1}: ${slot.title}. Press enter to replace, arrow keys to move, delete to remove.`);
            } else {
                art.setAttribute('aria-label', `Slot ${index + 1}: empty. Press enter to add an album.`);
            }
        });
    }

    function fill(slot, album) {
        slot.dataset.id = album.id;
        slot.dataset.title = album.title;
        slot.dataset.artist = album.artist;
        slot.dataset.cover = album.cover;
        render(slot);
        relabel();
    }

    function clear(slot) {
        delete slot.dataset.id;
        delete slot.dataset.title;
        delete slot.dataset.artist;
        delete slot.dataset.cover;
        render(slot);
        relabel();
    }

    // move a slot to just before another node, sliding the others over (FLIP:
    // measure where everything was, move it, then animate from old spot to new)
    function moveSlot(slot, beforeNode) {
        const slots = allSlots();
        const oldBoxes = new Map(slots.map((s) => [s, s.getBoundingClientRect()]));

        list.insertBefore(slot, beforeNode);
        relabel();

        if (reduceMotion) {
            return;
        }

        const slides = [];
        for (const s of slots) {
            const oldBox = oldBoxes.get(s);
            const newBox = s.getBoundingClientRect();
            const dx = oldBox.left - newBox.left;
            const dy = oldBox.top - newBox.top;
            if (dx || dy) {
                const slide = s.animate(
                    [{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }],
                    { duration: 180, easing: 'ease-out' },
                );
                slides.push(slide.finished);
            }
        }

        // ignore drag events until the slots settle, otherwise a slot sliding
        // under the mouse can trigger another swap and make them jitter
        animating = true;
        Promise.allSettled(slides).then(() => {
            animating = false;
        });
    }

    // ---------- clicking and keys on the slots ----------
    list.addEventListener('click', (event) => {
        const slot = event.target.closest('.slot');
        if (!slot) {
            return;
        }
        if (event.target.closest('.slot-remove')) {
            clear(slot);
            slot.querySelector('.slot-art').focus();
        } else if (event.target.closest('.slot-art')) {
            openPicker(slot);
        }
    });

    list.addEventListener('keydown', (event) => {
        const art = event.target.closest('.slot-art');
        if (!art) {
            return;
        }
        const slot = art.closest('.slot');
        const filled = Boolean(slot.dataset.id);

        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            openPicker(slot);
        } else if (filled && (event.key === 'Delete' || event.key === 'Backspace')) {
            event.preventDefault();
            clear(slot);
            slot.querySelector('.slot-art').focus();
        } else if (filled && event.key === 'ArrowLeft' && slot.previousElementSibling) {
            event.preventDefault();
            moveSlot(slot, slot.previousElementSibling);
            art.focus(); // moving an element in the page drops its focus
        } else if (filled && event.key === 'ArrowRight' && slot.nextElementSibling) {
            event.preventDefault();
            moveSlot(slot, slot.nextElementSibling.nextElementSibling);
            art.focus();
        }
    });

    // ---------- drag to rearrange ----------
    list.addEventListener('dragstart', (event) => {
        const slot = event.target.closest('.slot');
        if (!slot || !slot.dataset.id) {
            event.preventDefault();
            return;
        }
        dragged = slot;
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData('text/plain', slot.dataset.title); // firefox won't drag without data

        // fade it on the next frame, after the browser has taken its drag picture
        requestAnimationFrame(() => slot.classList.add('is-dragging'));
    });

    list.addEventListener('dragover', (event) => {
        if (!dragged) {
            return;
        }
        event.preventDefault(); // allows dropping here
        event.dataTransfer.dropEffect = 'move';

        const target = event.target.closest('.slot');
        if (!target || target === dragged || animating) {
            return;
        }

        // moving right: go after the slot under the mouse. moving left: go before it.
        const slots = allSlots();
        const movingRight = slots.indexOf(target) > slots.indexOf(dragged);
        moveSlot(dragged, movingRight ? target.nextElementSibling : target);
    });

    list.addEventListener('drop', (event) => {
        if (dragged) {
            event.preventDefault(); // the slot already moved during dragover
        }
    });

    list.addEventListener('dragend', () => {
        if (dragged) {
            dragged.classList.remove('is-dragging');
            dragged = null;
        }
    });

    // ---------- album search popup ----------
    let searchTimer = null;
    let searchRequest = null; // lets an older search be cancelled when the user keeps typing

    function openPicker(slot) {
        pickingSlot = slot;
        input.value = '';
        results.replaceChildren();
        status.textContent = '';
        dialog.showModal();
        input.focus();
    }

    // put focus back on the slot that opened the popup
    dialog.addEventListener('close', () => {
        clearTimeout(searchTimer);
        if (searchRequest) {
            searchRequest.abort();
        }
        if (pickingSlot) {
            pickingSlot.querySelector('.slot-art').focus();
        }
        pickingSlot = null;
    });

    dialog.querySelector('.album-picker-close').addEventListener('click', () => dialog.close());

    // clicking the dark area around the popup closes it
    dialog.addEventListener('click', (event) => {
        if (event.target !== dialog) {
            return;
        }
        const box = dialog.getBoundingClientRect();
        const outside = event.clientX < box.left || event.clientX > box.right
                     || event.clientY < box.top || event.clientY > box.bottom;
        if (outside) {
            dialog.close();
        }
    });

    // wait until typing pauses before asking deezer
    input.addEventListener('input', () => {
        clearTimeout(searchTimer);
        const query = input.value.trim();
        if (!query) {
            if (searchRequest) {
                searchRequest.abort();
            }
            results.replaceChildren();
            status.textContent = '';
            return;
        }
        status.textContent = 'Searching…';
        searchTimer = setTimeout(() => search(query), 300);
    });

    async function search(query) {
        if (searchRequest) {
            searchRequest.abort();
        }
        searchRequest = new AbortController();

        try {
            const response = await fetch(`${searchUrl}?${new URLSearchParams({ q: query })}`,
                                         { signal: searchRequest.signal });
            const data = await response.json();
            showResults(data.albums);
        } catch (error) {
            if (error.name !== 'AbortError') {
                status.textContent = 'Search failed, try again.';
            }
        }
    }

    function showResults(albums) {
        // albums already in another slot can't be picked twice
        const taken = new Set(allSlots()
            .filter((slot) => slot !== pickingSlot && slot.dataset.id)
            .map((slot) => slot.dataset.id));

        results.replaceChildren();
        status.textContent = albums.length ? '' : 'No albums found.';

        for (const album of albums) {
            const choice = {
                id: String(album.id),
                title: album.title,
                artist: album.artist,
                cover: album.cover,
            };

            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'album-result';

            const img = document.createElement('img');
            img.src = album.cover;
            img.alt = '';

            // textContent, not innerHTML, so album titles can't inject markup
            const text = document.createElement('span');
            const title = document.createElement('strong');
            title.textContent = album.title;
            const artist = document.createElement('span');
            artist.className = 'album-result-artist';
            artist.textContent = album.artist;
            text.append(title, artist);

            button.append(img, text);

            if (taken.has(choice.id)) {
                button.disabled = true;
                const note = document.createElement('span');
                note.className = 'album-result-note';
                note.textContent = 'In your top four';
                button.append(note);
            }

            button.addEventListener('click', () => {
                fill(pickingSlot, choice);
                dialog.close();
            });

            const item = document.createElement('li');
            item.append(button);
            results.append(item);
        }
    }

    // keyboard: down arrow goes from the search box into the results, up/down
    // moves through them, enter in the search box picks the top result and
    // escape closes the popup
    function resultButtons() {
        return [...results.querySelectorAll('.album-result:not(:disabled)')];
    }

    input.addEventListener('keydown', (event) => {
        const buttons = resultButtons();
        if (event.key === 'ArrowDown' && buttons.length) {
            event.preventDefault();
            buttons[0].focus();
        } else if (event.key === 'Enter') {
            event.preventDefault();
            if (buttons.length) {
                buttons[0].click();
            }
        } else if (event.key === 'Escape') {
            // a search box with text in it would only clear itself, so close the popup here
            event.preventDefault();
            dialog.close();
        }
    });

    results.addEventListener('keydown', (event) => {
        const buttons = resultButtons();
        const index = buttons.indexOf(document.activeElement);
        if (index === -1) {
            return;
        }
        if (event.key === 'ArrowDown') {
            event.preventDefault();
            buttons[Math.min(index + 1, buttons.length - 1)].focus();
        } else if (event.key === 'ArrowUp') {
            event.preventDefault();
            (index === 0 ? input : buttons[index - 1]).focus();
        }
    });

    allSlots().forEach(render);
    relabel();
});
