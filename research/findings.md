# Nitpick compiler observations

## Moving an enum between lists

The [reproducer](../tests/compiler/move_enum.npk) moves one enum containing an owned buffer. It removes the only item from one list and pushes it onto another. No view or pointer is stored in the enum. This came up while testing an alternative to doubling the heap's cell table near the byte limit.

Run the following from the repository root with the [pinned tools](../.github/ci/pins.env). The failing case is an independent compiler probe outside the normal passing suite.

```sh
scripts/build.sh -O0 tests/compiler/move_enum.npk
scripts/build.sh -O2 tests/compiler/move_enum.npk
```

With Nitpick `2ab8d2c4b258d516400371dc8211d513b915d3cf` and LLVM 20.1.8, both commands stop with status 1 and four `NITPICK-BORROW-015` diagnostics at lines 8–10. The compiler reports an outstanding pointer into the first list from `list_pop`. Neither invocation emits its expected `build/O0/move_enum.ll` or `build/O2/move_enum.ll`. The expected behavior is a successful transfer of ownership and process exit 0.

For a control, keep the same buffer and list operations and change just the payload representation and module name.

```sh
mkdir -p build
sed -e 's/mod:move_enum;/mod:move_struct;/' \
    -e 's/enum:Item = { Empty; Data(buffer); };/struct:Item = { buffer:data; };/' \
    -e 's/Item.Data(buffer_new(3i64))/Item{ data: buffer_new(3i64) }/' \
    tests/compiler/move_enum.npk >build/move_struct.npk
scripts/build.sh -O0 build/move_struct.npk && build/O0/move_struct
scripts/build.sh -O2 build/move_struct.npk && build/O2/move_struct
```

Both control builds and executables exit 0. The engine keeps using the prelude's ordinary in-place list growth for the cell table. Recheck after a compiler pin change. Retire this observation when the original program builds and exits 0 at both levels. Any future change to the growth policy needs its own byte-budget and handle-lifetime tests.
