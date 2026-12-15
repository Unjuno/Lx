# Verified NetCDF4 file between archived LX profiles

The exact previously written [legacy-array.nc](../../../examples/legacy-netcdf/legacy-array.nc) (8,819 bytes, SHA `6a850474…`) was supplied to the tested Pyfive reader, without rerunning the writer. The scoped reader validated the file's exact identity and read a signed-int32 3×4 grid of values 0 through 11, sum 66. The 23-byte actual HDF5 chunk used shuffle and zlib level 4 with filter mask zero; it expanded to 48 bytes. A changed input was refused.

Writer pair `03ad477d… / b5f35e71…`; reader `ff58ba1e… / ddc2d57a…`. [Reader receipt](reader-terminal.json): one observed successful stop, 528 bytes of output, no stderr, 114,301,930/650M fuel, 7.732s, 96 MiB cap. Read-only local transport used two Base64 fragments; it does not establish general NetCDF/HDF5 compatibility, maximum-size behavior, or a hosted handoff.
