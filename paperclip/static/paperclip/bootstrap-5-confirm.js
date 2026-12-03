(function () {
    window.paperclipConfirmModal = function (container, options) {
        var opts = Object.assign(
            {
                heading: 'Please confirm',
                body: 'Body contents',
                closeBtnText: 'Close',
                confirmBtnText: 'Confirm',
                confirmBtnClass: 'btn-primary',
                callback: null
            },
            options || {}
        );

        container.innerHTML =
            '<div class="modal fade" tabindex="-1" aria-hidden="true">' +
              '<div class="modal-dialog modal-dialog-centered">' +
                '<div class="modal-content">' +
                  '<div class="modal-header">' +
                    '<h5 class="modal-title"></h5>' +
                    '<button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>' +
                  '</div>' +
                  '<div class="modal-body"></div>' +
                  '<div class="modal-footer">' +
                    '<button type="button" class="btn btn-secondary" data-bs-dismiss="modal"></button>' +
                    '<button type="button" class="btn" id="confirmYesBtn"></button>' +
                  '</div>' +
                '</div>' +
              '</div>' +
            '</div>';

        container.querySelector('.modal-title').textContent = opts.heading;
        container.querySelector('.modal-body').textContent = opts.body;
        container.querySelector('.modal-footer .btn-secondary').textContent = opts.closeBtnText;

        var confirmBtn = container.querySelector('#confirmYesBtn');
        confirmBtn.textContent = opts.confirmBtnText;
        opts.confirmBtnClass.split(/\s+/).forEach(function (cls) {
            if (cls) {
                confirmBtn.classList.add(cls);
            }
        });

        var modalEl = container.querySelector('.modal');
        var modalInstance =
            window.bootstrap &&
            window.bootstrap.Modal &&
            typeof window.bootstrap.Modal.getOrCreateInstance === 'function'
                ? window.bootstrap.Modal.getOrCreateInstance(modalEl)
                : null;

        if (modalInstance) {
            modalInstance.show();
        }

        confirmBtn.addEventListener('click', function () {
            if (typeof opts.callback === 'function') {
                opts.callback();
            }
            if (modalInstance) {
                modalInstance.hide();
            }
        });
    };
})();
