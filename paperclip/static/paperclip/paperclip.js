(function () {
    if (window._paperclipInitialized) {
        return;
    }
    window._paperclipInitialized = true;

    function markRequiredFields($container) {
        var selectors = [
            '#div_id_attachment_file label',
            '#div_id_attachment_video label',
            '#div_id_attachment_link label'
        ];
        selectors.forEach(function (selector) {
            var $label = $container.find(selector);
            if ($label.length && !$label.find('.asteriskField').length) {
                $label.addClass('requiredField');
                $label.append('<span class="asteriskField">*</span>');
            }
        });
    }

    function initMode($container) {
        var isCreate = $container.hasClass('create');
        var $video = $container.find('#id_attachment_video');
        var $link = $container.find('#id_attachment_link');
        var $file = $container.find('#id_attachment_file');

        if ($video.length && $video.val().length) {
            $video.prop('required', true);
            $container.find('#div_id_attachment_file').hide();
            $container.find('#div_id_attachment_link').hide();
            $container.find('#div_id_attachment_video').show();
            $container.find('input[name="embed"][value="Youtube"]').prop('checked', true);
        } else if ($link.length && $link.val().length) {
            $link.prop('required', true);
            $container.find('#div_id_attachment_file').hide();
            $container.find('#div_id_attachment_video').hide();
            $container.find('#div_id_attachment_link').show();
            $container.find('input[name="embed"][value="Link"]').prop('checked', true);
        } else {
            if (isCreate) {
                $file.prop('required', true);
            }
            $container.find('#div_id_attachment_file').show();
            $container.find('#div_id_attachment_video').hide();
            $container.find('#div_id_attachment_link').hide();
            $container.find('input[name="embed"][value="File"]').prop('checked', true);
        }
    }

    function watchFileInput($container) {
        var $form = $container.find('form.attachment');
        var $fileInput = $form.find('input[type="file"]');

        $fileInput.off('change.paperclip').on('change.paperclip', function (e) {
            var chosenFiles = e.currentTarget.files;
            if (!chosenFiles || chosenFiles.length === 0) {
                return;
            }
            var file = chosenFiles[0];
            var filename = file.name;

            // Update Bootstrap 4 custom-file label if present
            var $customLabel = $(this).next('.custom-file-label');
            if ($customLabel.length) {
                $customLabel.text(filename);
            }

            // Fill title input when editable (creation mode)
            var $titleInput = $form.find('input[name="title"]');
            if ($titleInput.length && !$titleInput.prop('readonly')) {
                $titleInput.val(filename.replace(/\.[^/.]+$/, ''));
            }

            // Live image preview inside modal form
            var $preview = $container.find('.attachment-file-preview');
            if ($preview.length) {
                var oldUrl = $preview.data('object-url');
                if (oldUrl && window.URL && window.URL.revokeObjectURL) {
                    window.URL.revokeObjectURL(oldUrl);
                }
                if (file.type && file.type.indexOf('image/') === 0 && window.URL && window.URL.createObjectURL) {
                    var objectUrl = window.URL.createObjectURL(file);
                    $preview.data('object-url', objectUrl);
                    $preview
                        .html($('<img class="img-thumbnail" style="max-height: 180px;">').attr('src', objectUrl).attr('alt', filename))
                        .removeClass('d-none');
                } else {
                    $preview.empty().addClass('d-none');
                }
            }
        });
    }

    function initFormContainer($container) {
        markRequiredFields($container);
        initMode($container);
        watchFileInput($container);
    }

    var $formWrapper = $('.file-attachment-form');
    var $formModal = $('#attachment-form-modal');

    if ($formWrapper.find('.create').length) {
        initFormContainer($formWrapper.find('.create'));
    }

    // Mode radio switching (scoped to the active container)
    $(document).on('click', '.file-attachment-form input[name="embed"][value="File"]', function () {
        var $container = $(this).closest('.create, .update');
        if ($container.hasClass('create')) {
            $container.find('#id_attachment_file').prop('required', true);
        }
        $container.find('#id_attachment_video').removeAttr('required');
        $container.find('#id_attachment_link').removeAttr('required');
        $container.find('#div_id_attachment_file').show();
        $container.find('#div_id_attachment_video').hide();
        $container.find('#div_id_attachment_link').hide();
    });
    $(document).on('click', '.file-attachment-form input[name="embed"][value="Youtube"]', function () {
        var $container = $(this).closest('.create, .update');
        $container.find('#id_attachment_file').removeAttr('required');
        $container.find('#id_attachment_link').removeAttr('required');
        $container.find('#id_attachment_video').prop('required', true);
        $container.find('#div_id_attachment_file').hide();
        $container.find('#div_id_attachment_link').hide();
        $container.find('#div_id_attachment_video').show();
    });
    $(document).on('click', '.file-attachment-form input[name="embed"][value="Link"]', function () {
        var $container = $(this).closest('.create, .update');
        $container.find('#id_attachment_file').removeAttr('required');
        $container.find('#id_attachment_video').removeAttr('required');
        $container.find('#id_attachment_link').prop('required', true);
        $container.find('#div_id_attachment_file').hide();
        $container.find('#div_id_attachment_video').hide();
        $container.find('#div_id_attachment_link').show();
    });

    //
    // Add attachment (Bootstrap 4 modal)
    //
    if ($formModal.length) {
        var $initialCreateForm = $formModal.find('.create form.attachment');
        var addFormUrl = $initialCreateForm.attr('action') || '';
        var addFormNext = $initialCreateForm.find('input[name="next"]').val() || '';
        var $modalSubmitBtn = $formModal.find('.attachment-modal-submit');

        $(document).on('click', '.add-attachment-action', function () {
            var $title = $formModal.find('.modal-title');
            $title.text($title.data('add-title'));
            $modalSubmitBtn.text($modalSubmitBtn.data('add-label'));
            $formModal.find('.update').empty().addClass('d-none');
            var $create = $formModal.find('.create');

            if (addFormUrl) {
                var url = addFormUrl;
                if (addFormNext) {
                    url += (url.indexOf('?') === -1 ? '?' : '&') + 'next=' + encodeURIComponent(addFormNext);
                }
                $create.addClass('d-none');
                $formModal.find('.loading').removeClass('d-none');
                $modalSubmitBtn.prop('disabled', true);
                $.get(url, function (html) {
                    $formModal.find('.loading').addClass('d-none');
                    $create.html(html).removeClass('d-none').show();
                    $modalSubmitBtn.prop('disabled', false);
                    initFormContainer($create);
                }).fail(function () {
                    $formModal.find('.loading').addClass('d-none');
                    $create.removeClass('d-none').show();
                    $modalSubmitBtn.prop('disabled', false);
                    initFormContainer($create);
                });
            } else {
                $formModal.find('.loading').addClass('d-none');
                $create.removeClass('d-none').show();
                $modalSubmitBtn.prop('disabled', false);
                initFormContainer($create);
            }
        });

        $modalSubmitBtn.on('click', function () {
            var $activeForm = $formModal.find('.create:not(.d-none) form.attachment, .update:not(.d-none) form.attachment').first();
            if (!$activeForm.length) {
                return;
            }
            var formEl = $activeForm[0];
            if (typeof formEl.requestSubmit === 'function') {
                formEl.requestSubmit();
            } else if (typeof formEl.reportValidity !== 'function' || formEl.reportValidity()) {
                $activeForm.trigger('submit');
            }
        });

        $formModal.on('hidden.bs.modal', function () {
            $formModal.find('.update').empty().addClass('d-none');
            $formModal.find('.loading').addClass('d-none');
            $modalSubmitBtn.prop('disabled', false);
        });

        // Submit form via AJAX so validation errors stay inside the modal
        $formModal.on('submit', 'form.attachment', function (e) {
            e.preventDefault();

            var $form = $(this);
            var $container = $form.closest('.create, .update');
            var $submitBtn = $modalSubmitBtn.add($form.find('input[type="submit"], button[type="submit"]'));
            $submitBtn.prop('disabled', true);

            $.ajax({
                url: $form.attr('action'),
                type: 'POST',
                data: new FormData(this),
                processData: false,
                contentType: false,
                headers: {'X-Requested-With': 'XMLHttpRequest'}
            }).done(function (data, textStatus, jqXHR) {
                var contentType = jqXHR.getResponseHeader('Content-Type') || '';
                if (contentType.indexOf('application/json') !== -1 && data.redirect_url) {
                    if (data.redirect_url === window.location.pathname + window.location.search) {
                        window.location.reload();
                    } else {
                        window.location.href = data.redirect_url;
                    }
                    return;
                }
                // Validation error: re-render crispy form inside the modal
                $container.html(data);
                $submitBtn.prop('disabled', false);
                initFormContainer($container);
            }).fail(function () {
                $submitBtn.prop('disabled', false);
            });
        });
    }

    //
    // Update attachment
    //
    $(document).on('click', '.update-action', function (e) {
        e.preventDefault();

        var $this = $(this);
        var $dropdownToggle = $this.closest('.btn-group, .dropdown').find('[data-toggle="dropdown"]');
        if ($dropdownToggle.length && $.fn.dropdown) {
            $dropdownToggle.dropdown('hide');
        }
        var updateUrl = $this.data('update-url');
        var fileTitle = $this.closest('tr').data('title') || '';

        if ($formModal.length) {
            var $title = $formModal.find('.modal-title');
            var $submitBtn = $formModal.find('.attachment-modal-submit');
            $title.text($title.data('update-title') + (fileTitle ? ' ' + fileTitle : ''));
            $submitBtn.text($submitBtn.data('update-label')).prop('disabled', true);
            $formModal.find('.create').addClass('d-none');
            $formModal.find('.update').empty().addClass('d-none');
            $formModal.find('.loading').removeClass('d-none');
            $formModal.modal('show');

            $.get(updateUrl, function (html) {
                var $update = $formModal.find('.update');
                $formModal.find('.loading').addClass('d-none');
                $update.html(html).removeClass('d-none');
                $submitBtn.prop('disabled', false);
                initFormContainer($update);
            }).fail(function () {
                $formModal.find('.loading').addClass('d-none');
                $submitBtn.prop('disabled', false);
            });
        } else {
            var $form = $('.file-attachment-form');
            var spinner = window.Spinner ? new Spinner({length: 3, radius: 5, width: 2}).spin($form[0]) : null;
            $.get(updateUrl, function (html) {
                $form.find('.create').hide();
                var $update = $form.find('.update');
                $update.html(html);
                initFormContainer($update);
                if (spinner) {
                    spinner.stop();
                }
                // On cancel, restore Create form
                $update.find('#button-id-cancel').on('click', function () {
                    $update.empty();
                    $form.find('.create').show();
                });
            });
        }
    });

    //
    // Lightbox modal for image attachments
    //
    var $lightboxModal = $('#attachment-lightbox-modal');
    if ($lightboxModal.length) {
        var lightboxItems = [];
        var lightboxIndex = 0;

        function showLightboxItem(index) {
            if (!lightboxItems.length) {
                return;
            }
            lightboxIndex = (index + lightboxItems.length) % lightboxItems.length;
            var $item = $(lightboxItems[lightboxIndex]);
            var src = $item.data('src');
            var title = $item.data('title') || '';
            var legend = $item.data('legend') || '';
            var author = $item.data('author') || '';
            var license = $item.data('license') || '';

            $lightboxModal.find('#attachment-lightbox-title').text(title);
            $lightboxModal.find('.attachment-lightbox-img').attr('src', src).attr('alt', title);
            $lightboxModal.find('.attachment-lightbox-legend').text(legend);

            var metaParts = [];
            if (author) {
                metaParts.push(author);
            }
            if (license) {
                metaParts.push(license);
            }
            $lightboxModal.find('.attachment-lightbox-meta').text(metaParts.join(' — '));
            $lightboxModal.find('.attachment-lightbox-original').attr('href', src);

            if (lightboxItems.length > 1) {
                $lightboxModal.find('.attachment-lightbox-prev, .attachment-lightbox-next').removeClass('d-none');
                $lightboxModal.find('.attachment-lightbox-counter')
                    .text((lightboxIndex + 1) + ' / ' + lightboxItems.length)
                    .removeClass('d-none');
            } else {
                $lightboxModal.find('.attachment-lightbox-prev, .attachment-lightbox-next, .attachment-lightbox-counter').addClass('d-none');
            }
        }

        $(document).on('click', '.attachment-lightbox-trigger', function (e) {
            e.preventDefault();
            lightboxItems = $('.attachment-lightbox-trigger').toArray();
            var idx = lightboxItems.indexOf(this);
            showLightboxItem(idx >= 0 ? idx : 0);
            $lightboxModal.modal('show');
        });

        $lightboxModal.on('click', '.attachment-lightbox-prev', function () {
            showLightboxItem(lightboxIndex - 1);
        });

        $lightboxModal.on('click', '.attachment-lightbox-next', function () {
            showLightboxItem(lightboxIndex + 1);
        });

        $(document).on('keydown.paperclipLightbox', function (e) {
            if (!$lightboxModal.hasClass('show') || lightboxItems.length <= 1) {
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
    $(document).on('click', '.delete-action', function (e) {
        e.preventDefault();

        var $this = $(this);
        var $dropdownToggle = $this.closest('.btn-group, .dropdown').find('[data-toggle="dropdown"]');
        if ($dropdownToggle.length && $.fn.dropdown) {
            $dropdownToggle.dropdown('hide');
        }
        var deleteUrl = $this.data('delete-url');
        var $modal = $('.confirm-modal');
        var $attachment = $this.closest('tr');

        $modal.confirmModal({
            heading: $modal.data('confirm-delete-heading'),
            body: $modal.data('confirm-delete-msg').replace('{file}', $attachment.data('title')),
            closeBtnText: $modal.data('confirm-delete-close-button'),
            confirmBtnText: $modal.data('confirm-delete-confirm-button'),
            confirmBtnClass: 'btn-danger',
            callback: function () {
                window.location = deleteUrl;
            }
        });
    });

    //
    // Click to star/unstar attachments
    //
    $(document).on('click', 'a.star, a.unstar', function (e) {
        var $this = $(this);
        e.preventDefault();

        // Pass parameter to unstar (see views.py code)
        var starUrl = $this.data('star-url');
        if ($this.hasClass('unstar')) {
            starUrl += '?unstar';
        }

        // Show spinner on link while AJAX
        var spinner = null;
        var $bsSpinner = null;
        if (window.Spinner) {
            spinner = new Spinner({length: 3, radius: 5, width: 2}).spin(this);
        } else {
            $bsSpinner = $('<span class="spinner-border spinner-border-sm ml-1" role="status" aria-hidden="true"></span>');
            $this.append($bsSpinner);
        }

        $.getJSON(starUrl)
            .always(function () {
                if (spinner) {
                    spinner.stop();
                }
                if ($bsSpinner) {
                    $bsSpinner.remove();
                }
            })
            .done(function (data) {
                // Replace the <img> icon after success
                var starIcon = $this.find('img').attr('src');
                starIcon = starIcon.replace(data.starred ? 'off' : 'on',
                                            data.starred ? 'on' : 'off');
                $this.find('img').attr('src', starIcon);
                $this.toggleClass('unstar star');
            });

        return false;
    });
})();
