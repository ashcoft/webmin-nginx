#!/usr/bin/perl
# index.cgi
# Display a list of all virtual servers, and links for various types

use HTML::Entities;
require './nginx-lib.pl';
&ReadParse();

# add virtual servers
my @virts = &get_servers();
foreach $v (@virts) {
  $idx = &indexof($v, @$conf);
  $sn = basename($v);
  $status = '<span style="color:darkgreen">' . $text{'status_enabled'} . '</span>';
  if (!-e "$config{'link_dir'}/$sn") {
    $status = $text{'status_disabled'};
  }
  push(@vidx, $sn);
  push(@vstatus, "$status");
  push(@vname, $sn);
  push(@vlink, "edit_server.cgi?editfile=$sn");
  push(@vroot, &find_directives($v, 'root'));
  push(@vurl, encode_entities(&find_directives($v, 'server_name')));
}

# Page header
&ui_print_header(undef, $text{'index_title'}, "", undef, 1, 1, undef,
  &restart_button() . "<br>".
  &help_search_link("nginx", "man", "doc", "google"), undef, undef,
  &text('index_version', $nginfo{'version'}));

print '<div style="background:#fffdba; padding:10px; margin:20px 0;">' . $config{'messages'} . '</div>' if $config{'messages'};
$config{'messages'} = '';
save_module_config();
&ui_print_header(undef, $text{'index_title'}, "", undef, 1, 1);

@tabs = (['global', 'Global Configuration'], ['existing', 'Existing Virtual Hosts'], ['create', 'Create Virtual Host']);

print ui_tabs_start(\@tabs, 'mode', 'existing');

print ui_tabs_start_tab('mode', 'global');
  $global_icon = { "icon" => "images/nginx_edit.png",
    "name" => $text{'gl_edit'},
    "link" => "edit_server.cgi?editfile=$config{'nginx_conf'}" };
  $proxy_icon = { "icon" => "images/edit_proxy.png",
    "name" => $text{'gl_proxy'},
    "link" => "edit_server.cgi?editfile=proxy.conf" };
  $det_icon = { "icon" => "images/nginx_details.png",
    "name" => $text{'gl_details'},
    "link" => "details.cgi" };
  &config_icons($global_icon, $proxy_icon, $det_icon);
print ui_tabs_end_tab('mode', 'global');

print ui_tabs_start_tab('mode', 'existing');
  @links = ( );
  push(@links, &select_all_link("d"), &select_invert_link("d"));
  print &ui_form_start("update_server.cgi", "get");
  print &ui_links_row(\@links);
  print &ui_columns_start([
    $text{'index_select'},
    $text{'index_status'},
    $text{'index_name'},
#     $text{'index_addr'},
#     $text{'index_port'},
    $text{'index_root'},
    $text{'index_url'} ], 100);
  for($i=0; $i<@vname; $i++) {
    my @cols;
    push(@cols, "$vstatus[$i]");
    push(@cols, "<a href=\"$vlink[$i]\">$vname[$i]</a>");
#     push(@cols, &html_escape($vaddr[$i]));
#     push(@cols, &html_escape($vport[$i]));
    push(@cols, &html_escape($vroot[$i]));
    push(@cols, "<a href=\"//$vurl[$i]\">$vurl[$i]</a>");
    print &ui_checked_columns_row(\@cols, undef,"d", $vidx[$i]);
  }
  print &ui_columns_end();
  print &ui_links_row(\@links);
  print &ui_select("action", "",
    [ ['_none', $text{'opt_select'}], ['enable', $text{'opt_enable'}], ['disable', $text{'opt_disable'}], ['delete', $text{'opt_delete'}] ]);
  print &ui_form_end([ [ "submit", $text{'btn_submit'} ] ]);
  # Delete is destructive. Confirmation is an inline bar rather than a modal or
  # window.confirm: content blockers hide modal-class elements, and browsers let
  # a user silence window.confirm permanently after a few prompts.
  print '<div id="nginx-confirm-bar" hidden style="margin:10px 0;padding:10px 14px;'.
        'border:1px solid #d9534f;border-radius:6px;background:#fdf2f2;'.
        'gap:12px;align-items:center;flex-wrap:wrap;display:none;color:#1f2937">'.
        '<span style="font-weight:600">'.&html_escape($text{'confirm_delete'}).'</span>'.
        '<button type="button" id="nginx-confirm-yes" class="btn btn-danger">'.
        &html_escape($text{'confirm_yes'}).'</button>'.
        '<button type="button" id="nginx-confirm-no" class="btn">'.
        &html_escape($text{'confirm_no'}).'</button></div>';
  print <<'EOF';
<script type="text/javascript">
(function () {
  var form = document.querySelector('form[action="update_server.cgi"]');
  var bar = document.getElementById('nginx-confirm-bar');
  if (!form || !bar) return;
  var yes = document.getElementById('nginx-confirm-yes');
  var no = document.getElementById('nginx-confirm-no');
  var allow = false;

  function isDelete() {
    var action = form.querySelector('select[name="action"]');
    return !!action && action.value === 'delete' &&
      form.querySelectorAll('input[name="d"]:checked').length > 0;
  }

  function showBar() {
    bar.style.display = 'flex';
    if (bar.scrollIntoView) bar.scrollIntoView({ block: 'center' });
  }

  function submitNow() {
    allow = true;
    var submit = form.querySelector('input[type="submit"][name="submit"]');
    if (submit) submit.click();
    else form.submit();
  }

  /* Intercept the styled submit button before the theme's own handler. */
  document.addEventListener('click', function (event) {
    var button = event.target.closest &&
      event.target.closest('button.ui_form_end_submit');
    if (!button || button.closest('#nginx-confirm-bar')) return;
    if (allow || !isDelete()) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    showBar();
  }, true);

  /* Belt and braces: block any other submit path until confirmed. */
  form.addEventListener('submit', function (event) {
    if (allow || !isDelete()) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    showBar();
  }, true);

  yes.addEventListener('click', function () {
    bar.style.display = 'none';
    submitNow();
  });

  no.addEventListener('click', function () {
    bar.style.display = 'none';
  });
})();
</script>
EOF
print ui_tabs_end_tab('mode', 'existing');

print ui_tabs_start_tab('mode', 'create');
  #plain open document creation here
  print &ui_form_start("create_server.cgi", "form-data");

    print &ui_table_start($text{'index_create'}, undef, 2);
    print &ui_table_row("Server Name",
      &ui_textbox("newserver", undef, 40));

    print &ui_table_row("Config",
      &ui_textarea("directives", undef, 25, 80, undef, undef,"style='width:100%'"));

    print &ui_table_row("",
      &ui_submit($text{'save'}));

    print &ui_table_end();
  print &ui_form_end();
print ui_tabs_end_tab('mode', 'create');

print ui_tabs_end();

ui_print_footer("/", $text{'index'});
