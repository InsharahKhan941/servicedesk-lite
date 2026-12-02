// ServiceDesk Lite UI behaviour (no inline scripts: the CSP only allows files from this site).
(function () {
  document.querySelectorAll('[data-toggle-nav]').forEach(function (b) {
    // Wide screens: the navigator is open by default and the button collapses it. Small screens: it is
    // closed by default (pure CSS, so it never slides away on page load) and the button opens it.
    b.addEventListener('click', function () {
      var small = window.matchMedia('(max-width: 800px)').matches;
      document.body.classList.toggle(small ? 'nav-open' : 'nav-collapsed');
    });
  });
  document.querySelectorAll('[data-dismiss-flash]').forEach(function (b) {
    b.addEventListener('click', function () { b.parentElement.remove(); });
  });
  document.querySelectorAll('[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) { if (!window.confirm(f.dataset.confirm)) e.preventDefault(); });
  });
  var input = document.getElementById('navFilter');
  if (input) {
    var groups = document.querySelectorAll('.app-group');
    var empty = document.querySelector('.nav-empty');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase(), any = false;
      groups.forEach(function (g) {
        var groupHit = g.querySelector('summary').textContent.toLowerCase().indexOf(q) >= 0, shown = 0;
        g.querySelectorAll('.module').forEach(function (m) {
          var hit = !q || groupHit || m.textContent.toLowerCase().indexOf(q) >= 0;
          m.hidden = !hit; if (hit) shown++;
        });
        g.hidden = shown === 0;
        if (q && shown) g.open = true;
        any = any || shown > 0;
      });
      if (empty) empty.hidden = any;
    });
  }
})();

// Ticket forms: live priority preview (Impact x Urgency), engineers filtered by assignment group,
// resolution fields shown when "Resolved" is chosen. The server re-validates everything.
(function () {
  var MATRIX = { '1,1': 1, '1,2': 2, '1,3': 3, '2,1': 2, '2,2': 3, '2,3': 4, '3,1': 3, '3,2': 4, '3,3': 4 };
  var LABELS = { 1: '1 - Critical', 2: '2 - High', 3: '3 - Moderate', 4: '4 - Low' };
  var impact = document.querySelector('[name=impact][data-priority-input]');
  var urgency = document.querySelector('[name=urgency][data-priority-input]');
  var out = document.querySelector('[data-priority-output]');
  function updatePriority() {
    if (impact && urgency && out) out.value = LABELS[MATRIX[impact.value + ',' + urgency.value]] || '';
  }
  if (impact && urgency) { impact.addEventListener('change', updatePriority); urgency.addEventListener('change', updatePriority); updatePriority(); }

  var group = document.querySelector('[data-group-select]');
  var assignee = document.querySelector('[data-assignee-select]');
  function filterAssignees() {
    if (!group || !assignee) return;
    var g = group.value, selectedOk = false;
    Array.prototype.forEach.call(assignee.options, function (o) {
      var show = o.dataset.team === '*' || o.dataset.team === g;
      o.hidden = !show; o.disabled = !show;
      if (show && o.selected) selectedOk = true;
    });
    if (!selectedOk) assignee.value = 'none';
  }
  if (group && assignee) { group.addEventListener('change', filterAssignees); filterAssignees(); }

  var state = document.querySelector('[data-state-select]');
  var resolution = document.querySelector('[data-resolution-fields]');
  if (state && resolution) {
    var initiallyShown = !resolution.hidden;
    state.addEventListener('change', function () { resolution.hidden = !(initiallyShown || state.value === 'resolved'); });
  }
})();

// Attachments: check count, size and type before uploading, so the user is told straight away.
// The server applies the same rules (and checks the file content) regardless.
(function () {
  document.querySelectorAll('[data-file-picker]').forEach(function (input) {
    var form = input.form, button = form && form.querySelector('[data-upload-button]');
    var message = input.parentElement.querySelector('[data-file-message]');
    var defaultText = message ? message.textContent : '';
    var allowed = (input.getAttribute('accept') || '').toLowerCase().split(',');
    var maxBytes = parseInt(input.dataset.maxBytes, 10), maxFiles = parseInt(input.dataset.maxFiles, 10);
    function check() {
      var problems = [], files = Array.prototype.slice.call(input.files || []);
      if (files.length > maxFiles) problems.push('Choose at most ' + maxFiles + ' files.');
      files.forEach(function (f) {
        var dot = f.name.lastIndexOf('.'), ext = dot >= 0 ? f.name.slice(dot).toLowerCase() : '';
        if (allowed.indexOf(ext) < 0) problems.push(f.name + ': this file type is not allowed.');
        else if (f.size > maxBytes) problems.push(f.name + ' is larger than ' + input.dataset.maxMb + ' MB.');
        else if (f.size === 0) problems.push(f.name + ' is empty.');
      });
      input.setCustomValidity(problems.join(' '));
      if (message) {
        message.textContent = problems.length ? problems.join(' ') : defaultText;
        message.classList.toggle('upload-error', problems.length > 0);
      }
      return problems.length === 0;
    }
    input.addEventListener('change', check);
    if (form) form.addEventListener('submit', function (e) {
      if (!check()) { e.preventDefault(); return; }
      if (button && input.files && input.files.length) {
        setTimeout(function () { button.disabled = true; button.textContent = 'Uploading…'; }, 0);
      }
    });
  });
})();

// V2-2: show what the chosen priority means (response and resolution targets). The server sets the SLA.
(function () {
  document.querySelectorAll('[data-sla-select]').forEach(function (select) {
    var hint = select.parentElement.querySelector('[data-sla-hint]');
    if (!hint) return;
    var base = hint.textContent;
    function show() {
      var opt = select.options[select.selectedIndex];
      hint.textContent = opt && opt.dataset.sla ? 'Target: ' + opt.dataset.sla + '.' : base;
    }
    select.addEventListener('change', show); show();
  });
})();

// V2-2: engineer Update form shows the state-change reason only when the chosen state needs one;
// the Communication panel highlights public vs internal.
(function () {
  var state = document.querySelector('[data-state-select]');
  var reason = document.querySelector('[data-reason-field]');
  if (state && reason) {
    var toggle = function () {
      var opt = state.options[state.selectedIndex], req = (opt && opt.dataset.requires) || '';
      reason.hidden = !(req.indexOf('reason') >= 0 || req.indexOf('comment') >= 0);
    };
    state.addEventListener('change', toggle); toggle();
  }
  document.querySelectorAll('.comm-vis').forEach(function (group) {
    var area = group.parentElement.querySelector('textarea');
    group.querySelectorAll('input[type=radio]').forEach(function (radio) {
      radio.addEventListener('change', function () {
        group.querySelectorAll('label').forEach(function (l) { l.classList.toggle('on', l.contains(radio) && radio.checked); });
        if (area) area.classList.toggle('worknote', radio.value === 'internal' && radio.checked);
      });
    });
  });
})();

// V2-4 change form: show the implementing team's two configured approvers (display only; the server snapshots them)
document.querySelectorAll('[data-approver-team]').forEach(function (sel) {
  var box = document.querySelector('[data-approver-preview]');
  if (!box) return;
  function show() {
    var o = sel.options[sel.selectedIndex];
    if (!o || !o.value) { box.innerHTML = '<span class="muted">Choose the implementing team to see its two approvers.</span>'; return; }
    var names = o.getAttribute('data-approvers'), problem = o.getAttribute('data-problem');
    box.textContent = '';
    var s = document.createElement('span');
    if (problem) { s.className = 'text-danger'; s.textContent = problem + ' Submission will be refused until an administrator fixes it.'; }
    else { s.textContent = names + ' • both pending until you submit. Both must approve.'; }
    box.appendChild(s);
  }
  sel.addEventListener('change', show); show();
});
