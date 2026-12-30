/* org.freedesktop.portal.FileChooser.OpenFile over libdbus. Blocking; one call per connection. */
#include <dbus/dbus.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define DEST "org.freedesktop.portal.Desktop"
#define OBJ "/org/freedesktop/portal/desktop"
#define REQ "org.freedesktop.portal.Request"
#define CHOOSER "org.freedesktop.portal.FileChooser"

enum { SELECTED = 0, CANCELLED = 1, TIMEOUT = 2, UNAVAILABLE = -1, BAD_REPLY = -2 };

static int64_t now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

/* one {sv} entry; value is a basic type */
static void option(DBusMessageIter *dict, const char *key, int type, const void *value) {
    DBusMessageIter e, v;
    char sig[2] = {(char)type, 0};
    dbus_message_iter_open_container(dict, DBUS_TYPE_DICT_ENTRY, NULL, &e);
    dbus_message_iter_append_basic(&e, DBUS_TYPE_STRING, &key);
    dbus_message_iter_open_container(&e, DBUS_TYPE_VARIANT, sig, &v);
    dbus_message_iter_append_basic(&v, type, value);
    dbus_message_iter_close_container(&e, &v);
    dbus_message_iter_close_container(dict, &e);
}

/* filters: a(sa(us)) = [("Images", [(0, glob)...])] */
static void image_filter(DBusMessageIter *dict) {
    static const char *globs[] = {"*.png", "*.jpg", "*.jpeg", "*.jfif", "*.webp",
                                  "*.PNG", "*.JPG", "*.JPEG", "*.JFIF", "*.WEBP"};
    const char *key = "filters", *name = "Images";
    dbus_uint32_t glob_kind = 0;
    DBusMessageIter e, v, list, filter, pats, pat;
    dbus_message_iter_open_container(dict, DBUS_TYPE_DICT_ENTRY, NULL, &e);
    dbus_message_iter_append_basic(&e, DBUS_TYPE_STRING, &key);
    dbus_message_iter_open_container(&e, DBUS_TYPE_VARIANT, "a(sa(us))", &v);
    dbus_message_iter_open_container(&v, DBUS_TYPE_ARRAY, "(sa(us))", &list);
    dbus_message_iter_open_container(&list, DBUS_TYPE_STRUCT, NULL, &filter);
    dbus_message_iter_append_basic(&filter, DBUS_TYPE_STRING, &name);
    dbus_message_iter_open_container(&filter, DBUS_TYPE_ARRAY, "(us)", &pats);
    for (size_t i = 0; i < sizeof globs / sizeof *globs; i++) {
        dbus_message_iter_open_container(&pats, DBUS_TYPE_STRUCT, NULL, &pat);
        dbus_message_iter_append_basic(&pat, DBUS_TYPE_UINT32, &glob_kind);
        dbus_message_iter_append_basic(&pat, DBUS_TYPE_STRING, &globs[i]);
        dbus_message_iter_close_container(&pats, &pat);
    }
    dbus_message_iter_close_container(&filter, &pats);
    dbus_message_iter_close_container(&list, &filter);
    dbus_message_iter_close_container(&v, &list);
    dbus_message_iter_close_container(&e, &v);
    dbus_message_iter_close_container(dict, &e);
}

static int hex(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

/* file://[host]/percent%20encoded -> NUL-terminated path */
static int uri_to_path(const char *uri, uint8_t *out, size_t cap) {
    if (strncmp(uri, "file://", 7) != 0) return BAD_REPLY;
    const char *p = strchr(uri + 7, '/');
    if (!p) return BAD_REPLY;
    size_t n = 0;
    while (*p) {
        int c = (unsigned char)*p++;
        if (c == '%' && hex(p[0]) >= 0 && hex(p[1]) >= 0) {
            c = hex(p[0]) * 16 + hex(p[1]);
            p += 2;
            if (c == 0) return BAD_REPLY;
        }
        if (n + 1 >= cap) return BAD_REPLY;
        out[n++] = (uint8_t)c;
    }
    out[n] = 0;
    return SELECTED;
}

/* Response(u code, a{sv} results) */
static int parse_response(DBusMessage *m, uint8_t *out, size_t cap) {
    DBusMessageIter args, dict, entry, var, uris;
    dbus_uint32_t code;
    if (!dbus_message_iter_init(m, &args) || dbus_message_iter_get_arg_type(&args) != DBUS_TYPE_UINT32)
        return BAD_REPLY;
    dbus_message_iter_get_basic(&args, &code);
    if (code != 0) return CANCELLED;
    if (!dbus_message_iter_next(&args) || dbus_message_iter_get_arg_type(&args) != DBUS_TYPE_ARRAY)
        return BAD_REPLY;
    dbus_message_iter_recurse(&args, &dict);
    for (; dbus_message_iter_get_arg_type(&dict) == DBUS_TYPE_DICT_ENTRY; dbus_message_iter_next(&dict)) {
        const char *key, *uri;
        dbus_message_iter_recurse(&dict, &entry);
        dbus_message_iter_get_basic(&entry, &key);
        if (strcmp(key, "uris") != 0 || !dbus_message_iter_next(&entry)) continue;
        dbus_message_iter_recurse(&entry, &var);
        if (dbus_message_iter_get_arg_type(&var) != DBUS_TYPE_ARRAY) return BAD_REPLY;
        dbus_message_iter_recurse(&var, &uris);
        if (dbus_message_iter_get_arg_type(&uris) != DBUS_TYPE_STRING) return BAD_REPLY;
        dbus_message_iter_get_basic(&uris, &uri);
        return uri_to_path(uri, out, cap);
    }
    return BAD_REPLY;
}

static int run(DBusConnection *bus, const char *title, int directory, int64_t timeout_ms,
               uint8_t *out, size_t cap) {
    static unsigned serial;
    char token[64], handle[256], sender[128], rule[512];
    snprintf(token, sizeof token, "upscayl_%ld_%u", (long)getpid(), ++serial);
    snprintf(sender, sizeof sender, "%s", dbus_bus_get_unique_name(bus) + 1);
    for (char *c = sender; *c; c++)
        if (*c == '.') *c = '_';
    snprintf(handle, sizeof handle, OBJ "/request/%s/%s", sender, token);
    /* subscribe before calling so the Response cannot be missed */
    snprintf(rule, sizeof rule, "type='signal',interface='" REQ "',member='Response',path='%s'", handle);
    dbus_bus_add_match(bus, rule, NULL);

    DBusMessage *call = dbus_message_new_method_call(DEST, OBJ, CHOOSER, "OpenFile");
    DBusMessageIter args, dict;
    const char *parent = "", *tok = token;
    dbus_bool_t yes = TRUE, dir = directory != 0;
    dbus_message_iter_init_append(call, &args);
    dbus_message_iter_append_basic(&args, DBUS_TYPE_STRING, &parent);
    dbus_message_iter_append_basic(&args, DBUS_TYPE_STRING, &title);
    dbus_message_iter_open_container(&args, DBUS_TYPE_ARRAY, "{sv}", &dict);
    option(&dict, "handle_token", DBUS_TYPE_STRING, &tok);
    option(&dict, "modal", DBUS_TYPE_BOOLEAN, &yes);
    option(&dict, "directory", DBUS_TYPE_BOOLEAN, &dir);
    if (!directory) image_filter(&dict);
    dbus_message_iter_close_container(&args, &dict);
    DBusMessage *reply = dbus_connection_send_with_reply_and_block(bus, call, 10000, NULL);
    dbus_message_unref(call);
    if (!reply) return UNAVAILABLE;
    dbus_message_unref(reply);

    int64_t deadline = now_ms() + timeout_ms;
    for (;;) {
        DBusMessage *m;
        while ((m = dbus_connection_pop_message(bus))) {
            if (dbus_message_is_signal(m, REQ, "Response") && dbus_message_has_path(m, handle)) {
                int result = parse_response(m, out, cap);
                dbus_message_unref(m);
                return result;
            }
            dbus_message_unref(m);
        }
        if (timeout_ms > 0 && now_ms() >= deadline) {
            DBusMessage *close = dbus_message_new_method_call(DEST, handle, REQ, "Close");
            dbus_connection_send(bus, close, NULL);
            dbus_connection_flush(bus);
            dbus_message_unref(close);
            return TIMEOUT;
        }
        if (!dbus_connection_read_write(bus, 100)) return UNAVAILABLE;
    }
}

/* title: not NUL-terminated. out: NUL-terminated path on SELECTED. timeout_ms 0 = wait forever. */
int32_t upl_portal_open(const uint8_t *title, size_t title_len, int32_t directory,
                        int64_t timeout_ms, uint8_t *out, size_t cap) {
    char name[256];
    if (title_len >= sizeof name) title_len = sizeof name - 1;
    memcpy(name, title, title_len);
    name[title_len] = 0;
    if (!dbus_validate_utf8(name, NULL)) return BAD_REPLY;
    DBusConnection *bus = dbus_bus_get_private(DBUS_BUS_SESSION, NULL);
    if (!bus) return UNAVAILABLE;
    dbus_connection_set_exit_on_disconnect(bus, FALSE);
    int result = run(bus, name, directory, timeout_ms, out, cap);
    dbus_connection_close(bus);
    dbus_connection_unref(bus);
    return result;
}
