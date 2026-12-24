/* Functions that call others: one that needs a newer processor, and one that only the host has. Compiled with -mpopcnt. */
unsigned host(unsigned x);
__attribute__((noipa)) unsigned bits(unsigned long x) { return (unsigned)__builtin_popcountl(x); }
__attribute__((noipa, target("no-popcnt"))) unsigned more_bits(unsigned long x) { return bits(x) + 1; }
__attribute__((noipa)) unsigned asks_host(unsigned x) { return host(x) + 1; }
__attribute__((noipa)) unsigned asks_host_and_ends(unsigned x) { return host(x) + 1; }
