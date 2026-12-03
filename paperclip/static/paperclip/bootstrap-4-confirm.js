(function ($) {
    $.fn.extend({
        //pass the options variable to the function
        confirmModal: function (options) {
            var defaults = {
                heading: 'Please confirm',
                body: 'Body contents',
                closeBtnText: 'Close',
                confirmBtnText: 'Confirm',
                confirmBtnClass: 'btn-primary',
                callback: null
            };

            options = $.extend(defaults, options);

            var html = '<div class="modal fade" tabindex="-1" role="dialog" aria-hidden="true">' +
                         '<div class="modal-dialog modal-dialog-centered" role="document">' +
                           '<div class="modal-content">' +
                             '<div class="modal-header">' +
                               '<h5 class="modal-title">#Heading#</h5>' +
                               '<button type="button" class="close" data-dismiss="modal" aria-label="Close">' +
                                 '<span aria-hidden="true">&times;</span>' +
                               '</button>' +
                             '</div>' +
                             '<div class="modal-body">' +
                               '#Body#' +
                             '</div>' +
                             '<div class="modal-footer">' +
                               '<button type="button" class="btn btn-secondary" data-dismiss="modal">#Close#</button>' +
                               '<button type="button" class="btn #ConfirmClass#" id="confirmYesBtn">#Confirm#</button>' +
                             '</div>' +
                           '</div>' +
                         '</div>' +
                       '</div>';

            html = html
                .replace('#Heading#', options.heading)
                .replace('#Body#', options.body)
                .replace('#Close#', options.closeBtnText)
                .replace('#Confirm#', options.confirmBtnText)
                .replace('#ConfirmClass#', options.confirmBtnClass);

            var $context = $(this);
            $context.html(html);
            var $modal = $context.find('.modal');
            $modal.modal('show');
            $context.find('#confirmYesBtn').on('click', function () {
                if (options.callback !== null) {
                    options.callback();
                }
                $modal.modal('hide');
            });
        }
    });
})(jQuery);
