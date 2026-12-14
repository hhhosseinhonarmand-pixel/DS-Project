# target : dependencies | build_time
utils : src/utils.c | 2
core  : utils | 6
net   : utils core | 3
ui    : core src/ui.c | 5
app   : core ui net | 4
