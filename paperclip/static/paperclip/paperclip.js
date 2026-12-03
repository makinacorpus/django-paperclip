(function () {
    if (window._paperclipInitialized) {
        return;
    }
    window._paperclipInitialized = true;

    function isBootstrap5Modal() {
        return Boolean(
            window.bootstrap &&
            window.bootstrap.Modal &&
            typeof window.bootstrap.Modal.getOrCreateInstance === 'function'
        );
    }

    function showEl(el) {
        if (el) {
            el.style.display = '';
        }
    }

    function hideEl(el) {
        if (el) {
            el.style.display = 'none';
        }
    }

    function showModal(modalEl) {
        if (!modalEl) {
            return;
        }
        if (isBootstrap5Modal()) {
            window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
        } else if (window.jQuery && window.jQuery.fn && window.jQuery.fn.modal) {
            window.jQuery(modalEl).modal('show');
        }
    }

    function hideDropdown(triggerEl) {
        var group = triggerEl.closest('.btn-group, .dropdown');
        if (!group) {
            return;
        }
        var dropdownToggle = group.querySelector('[data-toggle="dropdown"], [data-bs-toggle="dropdown"]');
        if (!dropdownToggle) {
            return;
        }
        if (
            window.bootstrap &&
            window.bootstrap.Dropdown &&
            typeof window.bootstrap.Dropdown.getInstance === 'function'
        ) {
            var dropdown = window.bootstrap.Dropdown.getInstance(dropdownToggle);
            if (dropdown) {
                dropdown.hide();
            }
        } else if (window.jQuery && window.jQuery.fn && window.jQuery.fn.dropdown) {
            window.jQuery(dropdownToggle).dropdown('hide');
        }
    }

    function openConfirmModal(modalEl, options) {
        if (typeof window.paperclipConfirmModal === 'function') {
            window.paperclipConfirmModal(modalEl, options);
        } else if (window.jQuery && window.jQuery.fn && window.jQuery.fn.confirmModal) {
            window.jQuery(modalEl).confirmModal(options);
        } else if (window.confirm(options.body) && typeof options.callback === 'function') {
            options.callback();
        }
    }

    function markRequiredFields(container) {
        var selectors = [
            '#div_id_attachment_file label',
            '#div_id_attachment_video label',
            '#div_id_attachment_link label'
        ];
        selectors.forEach(function (selector) {
            var label = container.querySelector(selector);
            if (label && !label.querySelector('.asteriskField')) {
                label.classList.add('requiredField');
                var asterisk = document.createElement('span');
                asterisk.className = 'asteriskField';
                asterisk.textContent = '*';
                label.appendChild(asterisk);
            }
        });
    }

    function initMode(container) {
        var isCreate = container.classList.contains('create');
        var video = container.querySelector('#id_attachment_video');
        var link = container.querySelector('#id_attachment_link');
        var file = container.querySelector('#id_attachment_file');
        var fileDiv = container.querySelector('#div_id_attachment_file');
        var videoDiv = container.querySelector('#div_id_attachment_video');
        var linkDiv = container.querySelector('#div_id_attachment_link');

        if (video && video.value.length) {
            video.required = true;
            hideEl(fileDiv);
            hideEl(linkDiv);
            showEl(videoDiv);
            var youtubeRadio = container.querySelector('input[name="embed"][value="Youtube"]');
            if (youtubeRadio) {
                youtubeRadio.checked = true;
            }
        } else if (link && link.value.length) {
            link.required = true;
            hideEl(fileDiv);
            hideEl(videoDiv);
            showEl(linkDiv);
            var linkRadio = container.querySelector('input[name="embed"][value="Link"]');
            if (linkRadio) {
                linkRadio.checked = true;
            }
        } else {
            if (isCreate && file) {
                file.required = true;
            }
            showEl(fileDiv);
            hideEl(videoDiv);
            hideEl(linkDiv);
            var fileRadio = container.querySelector('input[name="embed"][value="File"]');
            if (fileRadio) {
                fileRadio.checked = true;
            }
        }
    }

    function watchFileInput(container) {
        var form = container.querySelector('form.attachment');
        if (!form) {
            return;
        }
        var fileInput = form.querySelector('input[type="file"]');
        if (!fileInput || fileInput.dataset.paperclipWatched) {
            return;
        }
        fileInput.dataset.paperclipWatched = 'true';

        fileInput.addEventListener('change', function (e) {
            var chosenFiles = e.currentTarget.files;
            if (!chosenFiles || chosenFiles.length === 0) {
                return;
            }
            var file = chosenFiles[0];
            var filename = file.name;

            // Update Bootstrap 4 custom-file label if present
            var nextEl = fileInput.nextElementSibling;
            if (nextEl && nextEl.classList.contains('custom-file-label')) {
                nextEl.textContent = filename;
            }

            // Fill title input when editable (creation mode)
            var titleInput = form.querySelector('input[name="title"]');
            if (titleInput && !titleInput.readOnly) {
                titleInput.value = filename.replace(/\.[^/.]+$/, '');
            }

            // Live image preview inside modal form
            var preview = container.querySelector('.attachment-file-preview');
            if (preview) {
                var oldUrl = preview.dataset.objectUrl;
                if (oldUrl && window.URL && window.URL.revokeObjectURL) {
                    window.URL.revokeObjectURL(oldUrl);
                }
                if (file.type && file.type.indexOf('image/') === 0 && window.URL && window.URL.createObjectURL) {
                    var objectUrl = window.URL.createObjectURL(file);
                    preview.dataset.objectUrl = objectUrl;
                    preview.innerHTML = '';
                    var img = document.createElement('img');
                    img.className = 'img-thumbnail';
                    img.style.maxHeight = '180px';
                    img.src = objectUrl;
                    img.alt = filename;
                    preview.appendChild(img);
                    preview.classList.remove('d-none');
                } else {
                    preview.innerHTML = '';
                    preview.classList.add('d-none');
                }
            }
        });
    }

    function initFormContainer(container) {
        markRequiredFields(container);
        initMode(container);
        watchFileInput(container);
    }

    var formWrapper = document.querySelector('.file-attachment-form');
    var formModal = document.getElementById('attachment-form-modal');

    if (formWrapper) {
        var initialCreate = formWrapper.querySelector('.create');
        if (initialCreate) {
            initFormContainer(initialCreate);
        }
    }

    // Mode radio switching (scoped to the active container)
    document.addEventListener('click', function (e) {
        var radio = e.target.closest('.file-attachment-form input[name="embed"]');
        if (!radio) {
            return;
        }
        var container = radio.closest('.create, .update');
        if (!container) {
            return;
        }
        var file = container.querySelector('#id_attachment_file');
        var video = container.querySelector('#id_attachment_video');
        var link = container.querySelector('#id_attachment_link');
        var fileDiv = container.querySelector('#div_id_attachment_file');
        var videoDiv = container.querySelector('#div_id_attachment_video');
        var linkDiv = container.querySelector('#div_id_attachment_link');

        if (radio.value === 'File') {
            if (container.classList.contains('create') && file) {
                file.required = true;
            }
            if (video) {
                video.removeAttribute('required');
            }
            if (link) {
                link.removeAttribute('required');
            }
            showEl(fileDiv);
            hideEl(videoDiv);
            hideEl(linkDiv);
        } else if (radio.value === 'Youtube') {
            if (file) {
                file.removeAttribute('required');
            }
            if (link) {
                link.removeAttribute('required');
            }
            if (video) {
                video.required = true;
            }
            hideEl(fileDiv);
            hideEl(linkDiv);
            showEl(videoDiv);
        } else if (radio.value === 'Link') {
            if (file) {
                file.removeAttribute('required');
            }
            if (video) {
                video.removeAttribute('required');
            }
            if (link) {
                link.required = true;
            }
            hideEl(fileDiv);
            hideEl(videoDiv);
            showEl(linkDiv);
        }
    });

    //
    // Add attachment (Bootstrap 4 / 5 modal)
    //
    if (formModal) {
        var initialCreateForm = formModal.querySelector('.create form.attachment');
        var addFormUrl = initialCreateForm ? initialCreateForm.getAttribute('action') || '' : '';
        var nextInput = initialCreateForm ? initialCreateForm.querySelector('input[name="next"]') : null;
        var addFormNext = nextInput ? nextInput.value || '' : '';
        var modalSubmitBtn = formModal.querySelector('.attachment-modal-submit');

        document.addEventListener('click', function (e) {
            if (!e.target.closest('.add-attachment-action')) {
                return;
            }
            var titleEl = formModal.querySelector('.modal-title');
            if (titleEl && titleEl.dataset.addTitle) {
                titleEl.textContent = titleEl.dataset.addTitle;
            }
            if (modalSubmitBtn && modalSubmitBtn.dataset.addLabel) {
                modalSubmitBtn.textContent = modalSubmitBtn.dataset.addLabel;
            }
            var updateEl = formModal.querySelector('.update');
            if (updateEl) {
                updateEl.innerHTML = '';
                updateEl.classList.add('d-none');
            }
            var createEl = formModal.querySelector('.create');
            var loadingEl = formModal.querySelector('.loading');

            if (addFormUrl && createEl) {
                var url = addFormUrl;
                if (addFormNext) {
                    url += (url.indexOf('?') === -1 ? '?' : '&') + 'next=' + encodeURIComponent(addFormNext);
                }
                createEl.classList.add('d-none');
                if (loadingEl) {
                    loadingEl.classList.remove('d-none');
                }
                if (modalSubmitBtn) {
                    modalSubmitBtn.disabled = true;
                }
                fetch(url, { credentials: 'same-origin' })
                    .then(function (response) {
                        if (!response.ok) {
                            throw new Error('HTTP ' + response.status);
                        }
                        return response.text();
                    })
                    .then(function (html) {
                        if (loadingEl) {
                            loadingEl.classList.add('d-none');
                        }
                        createEl.innerHTML = html;
                        createEl.classList.remove('d-none');
                        showEl(createEl);
                        if (modalSubmitBtn) {
                            modalSubmitBtn.disabled = false;
                        }
                        initFormContainer(createEl);
                    })
                    .catch(function () {
                        if (loadingEl) {
                            loadingEl.classList.add('d-none');
                        }
                        createEl.classList.remove('d-none');
                        showEl(createEl);
                        if (modalSubmitBtn) {
                            modalSubmitBtn.disabled = false;
                        }
                        initFormContainer(createEl);
                    });
            } else if (createEl) {
                if (loadingEl) {
                    loadingEl.classList.add('d-none');
                }
                createEl.classList.remove('d-none');
                showEl(createEl);
                if (modalSubmitBtn) {
                    modalSubmitBtn.disabled = false;
                }
                initFormContainer(createEl);
            }
        });

        if (modalSubmitBtn) {
            modalSubmitBtn.addEventListener('click', function () {
                var activeForm = formModal.querySelector(
                    '.create:not(.d-none) form.attachment, .update:not(.d-none) form.attachment'
                );
                if (!activeForm) {
                    return;
                }
                if (typeof activeForm.requestSubmit === 'function') {
                    activeForm.requestSubmit();
                } else if (typeof activeForm.reportValidity !== 'function' || activeForm.reportValidity()) {
                    activeForm.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
                }
            });
        }

        function resetFormModal() {
            var updateEl = formModal.querySelector('.update');
            var loadingEl = formModal.querySelector('.loading');
            if (updateEl) {
                updateEl.innerHTML = '';
                updateEl.classList.add('d-none');
            }
            if (loadingEl) {
                loadingEl.classList.add('d-none');
            }
            if (modalSubmitBtn) {
                modalSubmitBtn.disabled = false;
            }
        }

        formModal.addEventListener('hidden.bs.modal', resetFormModal);
        if (!isBootstrap5Modal() && window.jQuery) {
            window.jQuery(formModal).on('hidden.bs.modal', resetFormModal);
        }

        // Submit form via AJAX so validation errors stay inside the modal
        formModal.addEventListener('submit', function (e) {
            var form = e.target.closest('form.attachment');
            if (!form) {
                return;
            }
            e.preventDefault();

            var container = form.closest('.create, .update');
            var submitButtons = Array.prototype.slice.call(
                form.querySelectorAll('input[type="submit"], button[type="submit"]')
            );
            if (modalSubmitBtn) {
                submitButtons.push(modalSubmitBtn);
            }
            submitButtons.forEach(function (btn) {
                btn.disabled = true;
            });

            fetch(form.getAttribute('action'), {
                method: 'POST',
                body: new FormData(form),
                credentials: 'same-origin',
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            })
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error('HTTP ' + response.status);
                    }
                    var contentType = response.headers.get('Content-Type') || '';
                    if (contentType.indexOf('application/json') !== -1) {
                        return response.json().then(function (data) {
                            return { isJson: true, data: data };
                        });
                    }
                    return response.text().then(function (html) {
                        return { isJson: false, data: html };
                    });
                })
                .then(function (result) {
                    if (result.isJson && result.data.redirect_url) {
                        if (result.data.redirect_url === window.location.pathname + window.location.search) {
                            window.location.reload();
                        } else {
                            window.location.href = result.data.redirect_url;
                        }
                        return;
                    }
                    // Validation error: re-render crispy form inside the modal
                    if (container) {
                        container.innerHTML = result.data;
                        initFormContainer(container);
                    }
                    submitButtons.forEach(function (btn) {
                        btn.disabled = false;
                    });
                })
                .catch(function () {
                    submitButtons.forEach(function (btn) {
                        btn.disabled = false;
                    });
                });
        });
    }

    //
    // Update attachment
    //
    document.addEventListener('click', function (e) {
        var trigger = e.target.closest('.update-action');
        if (!trigger) {
            return;
        }
        e.preventDefault();

        hideDropdown(trigger);
        var updateUrl = trigger.dataset.updateUrl;
        var row = trigger.closest('tr');
        var fileTitle = row && row.dataset.title ? row.dataset.title : '';

        if (formModal) {
            var titleEl = formModal.querySelector('.modal-title');
            var submitBtn = formModal.querySelector('.attachment-modal-submit');
            var createEl = formModal.querySelector('.create');
            var updateEl = formModal.querySelector('.update');
            var loadingEl = formModal.querySelector('.loading');

            if (titleEl) {
                titleEl.textContent =
                    (titleEl.dataset.updateTitle || '') + (fileTitle ? ' ' + fileTitle : '');
            }
            if (submitBtn) {
                if (submitBtn.dataset.updateLabel) {
                    submitBtn.textContent = submitBtn.dataset.updateLabel;
                }
                submitBtn.disabled = true;
            }
            if (createEl) {
                createEl.classList.add('d-none');
            }
            if (updateEl) {
                updateEl.innerHTML = '';
                updateEl.classList.add('d-none');
            }
            if (loadingEl) {
                loadingEl.classList.remove('d-none');
            }
            showModal(formModal);

            fetch(updateUrl, { credentials: 'same-origin' })
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error('HTTP ' + response.status);
                    }
                    return response.text();
                })
                .then(function (html) {
                    if (loadingEl) {
                        loadingEl.classList.add('d-none');
                    }
                    if (updateEl) {
                        updateEl.innerHTML = html;
                        updateEl.classList.remove('d-none');
                        initFormContainer(updateEl);
                    }
                    if (submitBtn) {
                        submitBtn.disabled = false;
                    }
                })
                .catch(function () {
                    if (loadingEl) {
                        loadingEl.classList.add('d-none');
                    }
                    if (submitBtn) {
                        submitBtn.disabled = false;
                    }
                });
        } else if (formWrapper) {
            var spinner = window.Spinner
                ? new Spinner({ length: 3, radius: 5, width: 2 }).spin(formWrapper)
                : null;
            fetch(updateUrl, { credentials: 'same-origin' })
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error('HTTP ' + response.status);
                    }
                    return response.text();
                })
                .then(function (html) {
                    var createEl = formWrapper.querySelector('.create');
                    var updateEl = formWrapper.querySelector('.update');
                    hideEl(createEl);
                    if (updateEl) {
                        updateEl.innerHTML = html;
                        initFormContainer(updateEl);
                    }
                    if (spinner) {
                        spinner.stop();
                    }
                    // On cancel, restore Create form
                    var cancelBtn = updateEl ? updateEl.querySelector('#button-id-cancel') : null;
                    if (cancelBtn) {
                        cancelBtn.addEventListener('click', function () {
                            updateEl.innerHTML = '';
                            showEl(createEl);
                        });
                    }
                })
                .catch(function () {
                    if (spinner) {
                        spinner.stop();
                    }
                });
        }
    });

    //
    // Lightbox modal for image attachments
    //
    var lightboxModal = document.getElementById('attachment-lightbox-modal');
    if (lightboxModal) {
        var lightboxItems = [];
        var lightboxIndex = 0;

        function showLightboxItem(index) {
            if (!lightboxItems.length) {
                return;
            }
            lightboxIndex = (index + lightboxItems.length) % lightboxItems.length;
            var item = lightboxItems[lightboxIndex];
            var src = item.dataset.src || '';
            var title = item.dataset.title || '';
            var legend = item.dataset.legend || '';
            var author = item.dataset.author || '';
            var license = item.dataset.license || '';

            var titleEl = lightboxModal.querySelector('#attachment-lightbox-title');
            var imgEl = lightboxModal.querySelector('.attachment-lightbox-img');
            var legendEl = lightboxModal.querySelector('.attachment-lightbox-legend');
            var metaEl = lightboxModal.querySelector('.attachment-lightbox-meta');
            var originalEl = lightboxModal.querySelector('.attachment-lightbox-original');
            var prevBtn = lightboxModal.querySelector('.attachment-lightbox-prev');
            var nextBtn = lightboxModal.querySelector('.attachment-lightbox-next');
            var counterEl = lightboxModal.querySelector('.attachment-lightbox-counter');

            if (titleEl) {
                titleEl.textContent = title;
            }
            if (imgEl) {
                imgEl.src = src;
                imgEl.alt = title;
            }
            if (legendEl) {
                legendEl.textContent = legend;
            }

            var metaParts = [];
            if (author) {
                metaParts.push(author);
            }
            if (license) {
                metaParts.push(license);
            }
            if (metaEl) {
                metaEl.textContent = metaParts.join(' — ');
            }
            if (originalEl) {
                originalEl.href = src;
            }

            if (lightboxItems.length > 1) {
                if (prevBtn) {
                    prevBtn.classList.remove('d-none');
                }
                if (nextBtn) {
                    nextBtn.classList.remove('d-none');
                }
                if (counterEl) {
                    counterEl.textContent = (lightboxIndex + 1) + ' / ' + lightboxItems.length;
                    counterEl.classList.remove('d-none');
                }
            } else {
                if (prevBtn) {
                    prevBtn.classList.add('d-none');
                }
                if (nextBtn) {
                    nextBtn.classList.add('d-none');
                }
                if (counterEl) {
                    counterEl.classList.add('d-none');
                }
            }
        }

        document.addEventListener('click', function (e) {
            var trigger = e.target.closest('.attachment-lightbox-trigger');
            if (!trigger) {
                return;
            }
            e.preventDefault();
            lightboxItems = Array.prototype.slice.call(
                document.querySelectorAll('.attachment-lightbox-trigger')
            );
            var idx = lightboxItems.indexOf(trigger);
            showLightboxItem(idx >= 0 ? idx : 0);
            showModal(lightboxModal);
        });

        lightboxModal.addEventListener('click', function (e) {
            if (e.target.closest('.attachment-lightbox-prev')) {
                showLightboxItem(lightboxIndex - 1);
            } else if (e.target.closest('.attachment-lightbox-next')) {
                showLightboxItem(lightboxIndex + 1);
            }
        });

        document.addEventListener('keydown', function (e) {
            if (!lightboxModal.classList.contains('show') || lightboxItems.length <= 1) {
                return;
            }
            if (e.key === 'ArrowLeft') {
                showLightboxItem(lightboxIndex - 1);
            } else if (e.key === 'ArrowRight') {
                showLightboxItem(lightboxIndex + 1);
            }
        });
    }

    //
    // Delete single attachment with confirm modal
    //
    document.addEventListener('click', function (e) {
        var trigger = e.target.closest('.delete-action');
        if (!trigger) {
            return;
        }
        e.preventDefault();

        hideDropdown(trigger);
        var deleteUrl = trigger.dataset.deleteUrl;
        var modalEl = document.querySelector('.confirm-modal');
        var attachmentRow = trigger.closest('tr');
        var title = attachmentRow && attachmentRow.dataset.title ? attachmentRow.dataset.title : '';

        openConfirmModal(modalEl, {
            heading: modalEl.dataset.confirmDeleteHeading,
            body: modalEl.dataset.confirmDeleteMsg.replace('{file}', title),
            closeBtnText: modalEl.dataset.confirmDeleteCloseButton,
            confirmBtnText: modalEl.dataset.confirmDeleteConfirmButton,
            confirmBtnClass: 'btn-danger',
            callback: function () {
                window.location = deleteUrl;
            }
        });
    });

    //
    // Click to star/unstar attachments
    //
    document.addEventListener('click', function (e) {
        var link = e.target.closest('a.star, a.unstar');
        if (!link) {
            return;
        }
        e.preventDefault();

        // Pass parameter to unstar (see views.py code)
        var starUrl = link.dataset.starUrl;
        if (link.classList.contains('unstar')) {
            starUrl += '?unstar';
        }

        // Show spinner on link while AJAX
        var spinner = null;
        var bsSpinner = null;
        if (window.Spinner) {
            spinner = new Spinner({ length: 3, radius: 5, width: 2 }).spin(link);
        } else {
            bsSpinner = document.createElement('span');
            bsSpinner.className = 'spinner-border spinner-border-sm ml-1 ms-1';
            bsSpinner.setAttribute('role', 'status');
            bsSpinner.setAttribute('aria-hidden', 'true');
            link.appendChild(bsSpinner);
        }

        fetch(starUrl, {
            credentials: 'same-origin',
            headers: { Accept: 'application/json' }
        })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error('HTTP ' + response.status);
                }
                return response.json();
            })
            .then(function (data) {
                // Replace the <img> icon after success
                var img = link.querySelector('img');
                if (img) {
                    var starIcon = img.getAttribute('src') || '';
                    starIcon = starIcon.replace(
                        data.starred ? 'off' : 'on',
                        data.starred ? 'on' : 'off'
                    );
                    img.setAttribute('src', starIcon);
                }
                link.classList.toggle('unstar');
                link.classList.toggle('star');
            })
            .finally(function () {
                if (spinner) {
                    spinner.stop();
                }
                if (bsSpinner) {
                    bsSpinner.remove();
                }
            });
    });
})();
