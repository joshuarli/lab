add_library(mlx SHARED IMPORTED)
set_target_properties(mlx PROPERTIES
  IMPORTED_LOCATION "${MLX_ROOT}/lib/libmlx.dylib"
  INTERFACE_INCLUDE_DIRECTORIES "${MLX_ROOT}/include")
