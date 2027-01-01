/* Layout probe only: build the same source twice against the exact public
 * IREE PJRT 0.68 and OpenXLA PJRT 0.67 headers. No PJRT function is invoked.
 * Compare the actual emitted data extent; only the minor cell may differ.
 */
#include <stddef.h>
#include <stdint.h>
#include "xla/pjrt/c/pjrt_c_api.h"
#if !defined(__wasm32__) || !defined(__wasi__) || !defined(__wasip1__) || defined(__wasip2__)
#error "Expected genuine wasm32-wasip1 target"
#endif
#if PJRT_API_MAJOR != 0 || (PJRT_API_MINOR != 67 && PJRT_API_MINOR != 68)
#error "Unexpected pinned PJRT interface version"
#endif
_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4, "Wasm ABI required");
__attribute__((used, visibility("default")))
const uint32_t lx_pjrt_layout_v1[] = {
  (uint32_t)(0x4c58504a), /* magic */
  (uint32_t)(1), /* schema */
  (uint32_t)(PJRT_API_MAJOR), /* major */
  (uint32_t)(PJRT_API_MINOR), /* minor */
  (uint32_t)(sizeof(void *)), /* sizeof.pointer */
  (uint32_t)(sizeof(size_t)), /* sizeof.size_t */
  (uint32_t)(sizeof(int)), /* sizeof.int */
  (uint32_t)(sizeof(PJRT_Api)), /* sizeof.PJRT_Api */
  (uint32_t)(_Alignof(PJRT_Api)), /* alignof.PJRT_Api */
  (uint32_t)(PJRT_Api_STRUCT_SIZE), /* struct_size.PJRT_Api */
  (uint32_t)(offsetof(PJRT_Api, struct_size)), /* offsetof.PJRT_Api.struct_size */
  (uint32_t)(offsetof(PJRT_Api, extension_start)), /* offsetof.PJRT_Api.extension_start */
  (uint32_t)(offsetof(PJRT_Api, pjrt_api_version)), /* offsetof.PJRT_Api.pjrt_api_version */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Error_Destroy)), /* offsetof.PJRT_Api.PJRT_Error_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Error_Message)), /* offsetof.PJRT_Api.PJRT_Error_Message */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Error_GetCode)), /* offsetof.PJRT_Api.PJRT_Error_GetCode */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Plugin_Initialize)), /* offsetof.PJRT_Api.PJRT_Plugin_Initialize */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Plugin_Attributes)), /* offsetof.PJRT_Api.PJRT_Plugin_Attributes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Event_Destroy)), /* offsetof.PJRT_Api.PJRT_Event_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Event_IsReady)), /* offsetof.PJRT_Api.PJRT_Event_IsReady */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Event_Error)), /* offsetof.PJRT_Api.PJRT_Event_Error */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Event_Await)), /* offsetof.PJRT_Api.PJRT_Event_Await */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Event_OnReady)), /* offsetof.PJRT_Api.PJRT_Event_OnReady */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_Create)), /* offsetof.PJRT_Api.PJRT_Client_Create */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_Destroy)), /* offsetof.PJRT_Api.PJRT_Client_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_PlatformName)), /* offsetof.PJRT_Api.PJRT_Client_PlatformName */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_ProcessIndex)), /* offsetof.PJRT_Api.PJRT_Client_ProcessIndex */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_PlatformVersion)), /* offsetof.PJRT_Api.PJRT_Client_PlatformVersion */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_Devices)), /* offsetof.PJRT_Api.PJRT_Client_Devices */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_AddressableDevices)), /* offsetof.PJRT_Api.PJRT_Client_AddressableDevices */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_LookupDevice)), /* offsetof.PJRT_Api.PJRT_Client_LookupDevice */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_LookupAddressableDevice)), /* offsetof.PJRT_Api.PJRT_Client_LookupAddressableDevice */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_AddressableMemories)), /* offsetof.PJRT_Api.PJRT_Client_AddressableMemories */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_Compile)), /* offsetof.PJRT_Api.PJRT_Client_Compile */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_DefaultDeviceAssignment)), /* offsetof.PJRT_Api.PJRT_Client_DefaultDeviceAssignment */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_BufferFromHostBuffer)), /* offsetof.PJRT_Api.PJRT_Client_BufferFromHostBuffer */
  (uint32_t)(offsetof(PJRT_Api, PJRT_DeviceDescription_Id)), /* offsetof.PJRT_Api.PJRT_DeviceDescription_Id */
  (uint32_t)(offsetof(PJRT_Api, PJRT_DeviceDescription_ProcessIndex)), /* offsetof.PJRT_Api.PJRT_DeviceDescription_ProcessIndex */
  (uint32_t)(offsetof(PJRT_Api, PJRT_DeviceDescription_Attributes)), /* offsetof.PJRT_Api.PJRT_DeviceDescription_Attributes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_DeviceDescription_Kind)), /* offsetof.PJRT_Api.PJRT_DeviceDescription_Kind */
  (uint32_t)(offsetof(PJRT_Api, PJRT_DeviceDescription_DebugString)), /* offsetof.PJRT_Api.PJRT_DeviceDescription_DebugString */
  (uint32_t)(offsetof(PJRT_Api, PJRT_DeviceDescription_ToString)), /* offsetof.PJRT_Api.PJRT_DeviceDescription_ToString */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Device_GetDescription)), /* offsetof.PJRT_Api.PJRT_Device_GetDescription */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Device_IsAddressable)), /* offsetof.PJRT_Api.PJRT_Device_IsAddressable */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Device_LocalHardwareId)), /* offsetof.PJRT_Api.PJRT_Device_LocalHardwareId */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Device_AddressableMemories)), /* offsetof.PJRT_Api.PJRT_Device_AddressableMemories */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Device_DefaultMemory)), /* offsetof.PJRT_Api.PJRT_Device_DefaultMemory */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Device_MemoryStats)), /* offsetof.PJRT_Api.PJRT_Device_MemoryStats */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Memory_Id)), /* offsetof.PJRT_Api.PJRT_Memory_Id */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Memory_Kind)), /* offsetof.PJRT_Api.PJRT_Memory_Kind */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Memory_DebugString)), /* offsetof.PJRT_Api.PJRT_Memory_DebugString */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Memory_ToString)), /* offsetof.PJRT_Api.PJRT_Memory_ToString */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Memory_AddressableByDevices)), /* offsetof.PJRT_Api.PJRT_Memory_AddressableByDevices */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_Destroy)), /* offsetof.PJRT_Api.PJRT_Executable_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_Name)), /* offsetof.PJRT_Api.PJRT_Executable_Name */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_NumReplicas)), /* offsetof.PJRT_Api.PJRT_Executable_NumReplicas */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_NumPartitions)), /* offsetof.PJRT_Api.PJRT_Executable_NumPartitions */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_NumOutputs)), /* offsetof.PJRT_Api.PJRT_Executable_NumOutputs */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_SizeOfGeneratedCodeInBytes)), /* offsetof.PJRT_Api.PJRT_Executable_SizeOfGeneratedCodeInBytes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_GetCostAnalysis)), /* offsetof.PJRT_Api.PJRT_Executable_GetCostAnalysis */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_OutputMemoryKinds)), /* offsetof.PJRT_Api.PJRT_Executable_OutputMemoryKinds */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_OptimizedProgram)), /* offsetof.PJRT_Api.PJRT_Executable_OptimizedProgram */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_Serialize)), /* offsetof.PJRT_Api.PJRT_Executable_Serialize */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_Destroy)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_GetExecutable)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_GetExecutable */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_AddressableDevices)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_AddressableDevices */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_Delete)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_Delete */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_IsDeleted)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_IsDeleted */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_Execute)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_Execute */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_DeserializeAndLoad)), /* offsetof.PJRT_Api.PJRT_Executable_DeserializeAndLoad */
  (uint32_t)(offsetof(PJRT_Api, PJRT_LoadedExecutable_Fingerprint)), /* offsetof.PJRT_Api.PJRT_LoadedExecutable_Fingerprint */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_Destroy)), /* offsetof.PJRT_Api.PJRT_Buffer_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_ElementType)), /* offsetof.PJRT_Api.PJRT_Buffer_ElementType */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_Dimensions)), /* offsetof.PJRT_Api.PJRT_Buffer_Dimensions */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_UnpaddedDimensions)), /* offsetof.PJRT_Api.PJRT_Buffer_UnpaddedDimensions */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_DynamicDimensionIndices)), /* offsetof.PJRT_Api.PJRT_Buffer_DynamicDimensionIndices */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_GetMemoryLayout)), /* offsetof.PJRT_Api.PJRT_Buffer_GetMemoryLayout */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_OnDeviceSizeInBytes)), /* offsetof.PJRT_Api.PJRT_Buffer_OnDeviceSizeInBytes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_Device)), /* offsetof.PJRT_Api.PJRT_Buffer_Device */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_Memory)), /* offsetof.PJRT_Api.PJRT_Buffer_Memory */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_Delete)), /* offsetof.PJRT_Api.PJRT_Buffer_Delete */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_IsDeleted)), /* offsetof.PJRT_Api.PJRT_Buffer_IsDeleted */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_CopyToDevice)), /* offsetof.PJRT_Api.PJRT_Buffer_CopyToDevice */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_ToHostBuffer)), /* offsetof.PJRT_Api.PJRT_Buffer_ToHostBuffer */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_IsOnCpu)), /* offsetof.PJRT_Api.PJRT_Buffer_IsOnCpu */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_ReadyEvent)), /* offsetof.PJRT_Api.PJRT_Buffer_ReadyEvent */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_UnsafePointer)), /* offsetof.PJRT_Api.PJRT_Buffer_UnsafePointer */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_IncreaseExternalReferenceCount)), /* offsetof.PJRT_Api.PJRT_Buffer_IncreaseExternalReferenceCount */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_DecreaseExternalReferenceCount)), /* offsetof.PJRT_Api.PJRT_Buffer_DecreaseExternalReferenceCount */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_OpaqueDeviceMemoryDataPointer)), /* offsetof.PJRT_Api.PJRT_Buffer_OpaqueDeviceMemoryDataPointer */
  (uint32_t)(offsetof(PJRT_Api, PJRT_CopyToDeviceStream_Destroy)), /* offsetof.PJRT_Api.PJRT_CopyToDeviceStream_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_CopyToDeviceStream_AddChunk)), /* offsetof.PJRT_Api.PJRT_CopyToDeviceStream_AddChunk */
  (uint32_t)(offsetof(PJRT_Api, PJRT_CopyToDeviceStream_TotalBytes)), /* offsetof.PJRT_Api.PJRT_CopyToDeviceStream_TotalBytes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_CopyToDeviceStream_GranuleSize)), /* offsetof.PJRT_Api.PJRT_CopyToDeviceStream_GranuleSize */
  (uint32_t)(offsetof(PJRT_Api, PJRT_CopyToDeviceStream_CurrentBytes)), /* offsetof.PJRT_Api.PJRT_CopyToDeviceStream_CurrentBytes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_Create)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_Create */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_Destroy)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_PlatformName)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_PlatformName */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_PlatformVersion)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_PlatformVersion */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_GetDeviceDescriptions)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_GetDeviceDescriptions */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_Serialize)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_Serialize */
  (uint32_t)(offsetof(PJRT_Api, PJRT_TopologyDescription_Attributes)), /* offsetof.PJRT_Api.PJRT_TopologyDescription_Attributes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Compile)), /* offsetof.PJRT_Api.PJRT_Compile */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_OutputElementTypes)), /* offsetof.PJRT_Api.PJRT_Executable_OutputElementTypes */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_OutputDimensions)), /* offsetof.PJRT_Api.PJRT_Executable_OutputDimensions */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_CopyToMemory)), /* offsetof.PJRT_Api.PJRT_Buffer_CopyToMemory */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_CreateViewOfDeviceBuffer)), /* offsetof.PJRT_Api.PJRT_Client_CreateViewOfDeviceBuffer */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_Fingerprint)), /* offsetof.PJRT_Api.PJRT_Executable_Fingerprint */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_TopologyDescription)), /* offsetof.PJRT_Api.PJRT_Client_TopologyDescription */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Executable_GetCompiledMemoryStats)), /* offsetof.PJRT_Api.PJRT_Executable_GetCompiledMemoryStats */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Memory_Kind_Id)), /* offsetof.PJRT_Api.PJRT_Memory_Kind_Id */
  (uint32_t)(offsetof(PJRT_Api, PJRT_ExecuteContext_Create)), /* offsetof.PJRT_Api.PJRT_ExecuteContext_Create */
  (uint32_t)(offsetof(PJRT_Api, PJRT_ExecuteContext_Destroy)), /* offsetof.PJRT_Api.PJRT_ExecuteContext_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Buffer_CopyRawToHost)), /* offsetof.PJRT_Api.PJRT_Buffer_CopyRawToHost */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_Destroy)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_Destroy */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_TransferData)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_TransferData */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_CreateBuffersForAsyncHostToDevice)), /* offsetof.PJRT_Api.PJRT_Client_CreateBuffersForAsyncHostToDevice */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_RetrieveBuffer)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_RetrieveBuffer */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_Device)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_Device */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_BufferCount)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_BufferCount */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_BufferSize)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_BufferSize */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_SetBufferError)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_SetBufferError */
  (uint32_t)(offsetof(PJRT_Api, PJRT_AsyncHostToDeviceTransferManager_AddMetadata)), /* offsetof.PJRT_Api.PJRT_AsyncHostToDeviceTransferManager_AddMetadata */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_DmaMap)), /* offsetof.PJRT_Api.PJRT_Client_DmaMap */
  (uint32_t)(offsetof(PJRT_Api, PJRT_Client_DmaUnmap)), /* offsetof.PJRT_Api.PJRT_Client_DmaUnmap */
  (uint32_t)(sizeof(PJRT_Api_Version)), /* sizeof.PJRT_Api_Version */
  (uint32_t)(_Alignof(PJRT_Api_Version)), /* alignof.PJRT_Api_Version */
  (uint32_t)(PJRT_Api_Version_STRUCT_SIZE), /* struct_size.PJRT_Api_Version */
  (uint32_t)(offsetof(PJRT_Api_Version, struct_size)), /* offsetof.PJRT_Api_Version.struct_size */
  (uint32_t)(offsetof(PJRT_Api_Version, extension_start)), /* offsetof.PJRT_Api_Version.extension_start */
  (uint32_t)(offsetof(PJRT_Api_Version, major_version)), /* offsetof.PJRT_Api_Version.major_version */
  (uint32_t)(offsetof(PJRT_Api_Version, minor_version)), /* offsetof.PJRT_Api_Version.minor_version */
  (uint32_t)(sizeof(PJRT_Plugin_Initialize_Args)), /* sizeof.PJRT_Plugin_Initialize_Args */
  (uint32_t)(_Alignof(PJRT_Plugin_Initialize_Args)), /* alignof.PJRT_Plugin_Initialize_Args */
  (uint32_t)(PJRT_Plugin_Initialize_Args_STRUCT_SIZE), /* struct_size.PJRT_Plugin_Initialize_Args */
  (uint32_t)(offsetof(PJRT_Plugin_Initialize_Args, struct_size)), /* offsetof.PJRT_Plugin_Initialize_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Plugin_Initialize_Args, extension_start)), /* offsetof.PJRT_Plugin_Initialize_Args.extension_start */
  (uint32_t)(sizeof(PJRT_Client_Create_Args)), /* sizeof.PJRT_Client_Create_Args */
  (uint32_t)(_Alignof(PJRT_Client_Create_Args)), /* alignof.PJRT_Client_Create_Args */
  (uint32_t)(PJRT_Client_Create_Args_STRUCT_SIZE), /* struct_size.PJRT_Client_Create_Args */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, struct_size)), /* offsetof.PJRT_Client_Create_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, extension_start)), /* offsetof.PJRT_Client_Create_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, create_options)), /* offsetof.PJRT_Client_Create_Args.create_options */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, num_options)), /* offsetof.PJRT_Client_Create_Args.num_options */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, kv_get_callback)), /* offsetof.PJRT_Client_Create_Args.kv_get_callback */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, kv_get_user_arg)), /* offsetof.PJRT_Client_Create_Args.kv_get_user_arg */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, kv_put_callback)), /* offsetof.PJRT_Client_Create_Args.kv_put_callback */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, kv_put_user_arg)), /* offsetof.PJRT_Client_Create_Args.kv_put_user_arg */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, client)), /* offsetof.PJRT_Client_Create_Args.client */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, kv_try_get_callback)), /* offsetof.PJRT_Client_Create_Args.kv_try_get_callback */
  (uint32_t)(offsetof(PJRT_Client_Create_Args, kv_try_get_user_arg)), /* offsetof.PJRT_Client_Create_Args.kv_try_get_user_arg */
  (uint32_t)(sizeof(PJRT_Client_Destroy_Args)), /* sizeof.PJRT_Client_Destroy_Args */
  (uint32_t)(_Alignof(PJRT_Client_Destroy_Args)), /* alignof.PJRT_Client_Destroy_Args */
  (uint32_t)(PJRT_Client_Destroy_Args_STRUCT_SIZE), /* struct_size.PJRT_Client_Destroy_Args */
  (uint32_t)(offsetof(PJRT_Client_Destroy_Args, struct_size)), /* offsetof.PJRT_Client_Destroy_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Client_Destroy_Args, extension_start)), /* offsetof.PJRT_Client_Destroy_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Client_Destroy_Args, client)), /* offsetof.PJRT_Client_Destroy_Args.client */
  (uint32_t)(sizeof(PJRT_Client_Compile_Args)), /* sizeof.PJRT_Client_Compile_Args */
  (uint32_t)(_Alignof(PJRT_Client_Compile_Args)), /* alignof.PJRT_Client_Compile_Args */
  (uint32_t)(PJRT_Client_Compile_Args_STRUCT_SIZE), /* struct_size.PJRT_Client_Compile_Args */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, struct_size)), /* offsetof.PJRT_Client_Compile_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, extension_start)), /* offsetof.PJRT_Client_Compile_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, client)), /* offsetof.PJRT_Client_Compile_Args.client */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, program)), /* offsetof.PJRT_Client_Compile_Args.program */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, compile_options)), /* offsetof.PJRT_Client_Compile_Args.compile_options */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, compile_options_size)), /* offsetof.PJRT_Client_Compile_Args.compile_options_size */
  (uint32_t)(offsetof(PJRT_Client_Compile_Args, executable)), /* offsetof.PJRT_Client_Compile_Args.executable */
  (uint32_t)(sizeof(PJRT_Program)), /* sizeof.PJRT_Program */
  (uint32_t)(_Alignof(PJRT_Program)), /* alignof.PJRT_Program */
  (uint32_t)(PJRT_Program_STRUCT_SIZE), /* struct_size.PJRT_Program */
  (uint32_t)(offsetof(PJRT_Program, struct_size)), /* offsetof.PJRT_Program.struct_size */
  (uint32_t)(offsetof(PJRT_Program, extension_start)), /* offsetof.PJRT_Program.extension_start */
  (uint32_t)(offsetof(PJRT_Program, code)), /* offsetof.PJRT_Program.code */
  (uint32_t)(offsetof(PJRT_Program, code_size)), /* offsetof.PJRT_Program.code_size */
  (uint32_t)(offsetof(PJRT_Program, format)), /* offsetof.PJRT_Program.format */
  (uint32_t)(offsetof(PJRT_Program, format_size)), /* offsetof.PJRT_Program.format_size */
  (uint32_t)(sizeof(PJRT_Client_BufferFromHostBuffer_Args)), /* sizeof.PJRT_Client_BufferFromHostBuffer_Args */
  (uint32_t)(_Alignof(PJRT_Client_BufferFromHostBuffer_Args)), /* alignof.PJRT_Client_BufferFromHostBuffer_Args */
  (uint32_t)(PJRT_Client_BufferFromHostBuffer_Args_STRUCT_SIZE), /* struct_size.PJRT_Client_BufferFromHostBuffer_Args */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, struct_size)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, extension_start)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, client)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.client */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, data)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.data */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, type)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.type */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, dims)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.dims */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, num_dims)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.num_dims */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, byte_strides)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.byte_strides */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, num_byte_strides)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.num_byte_strides */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, host_buffer_semantics)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.host_buffer_semantics */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, device)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.device */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, memory)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.memory */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, device_layout)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.device_layout */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, done_with_host_buffer)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.done_with_host_buffer */
  (uint32_t)(offsetof(PJRT_Client_BufferFromHostBuffer_Args, buffer)), /* offsetof.PJRT_Client_BufferFromHostBuffer_Args.buffer */
  (uint32_t)(sizeof(PJRT_LoadedExecutable_Execute_Args)), /* sizeof.PJRT_LoadedExecutable_Execute_Args */
  (uint32_t)(_Alignof(PJRT_LoadedExecutable_Execute_Args)), /* alignof.PJRT_LoadedExecutable_Execute_Args */
  (uint32_t)(PJRT_LoadedExecutable_Execute_Args_STRUCT_SIZE), /* struct_size.PJRT_LoadedExecutable_Execute_Args */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, struct_size)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.struct_size */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, extension_start)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.extension_start */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, executable)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.executable */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, options)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.options */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, argument_lists)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.argument_lists */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, num_devices)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.num_devices */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, num_args)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.num_args */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, output_lists)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.output_lists */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, device_complete_events)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.device_complete_events */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Execute_Args, execute_device)), /* offsetof.PJRT_LoadedExecutable_Execute_Args.execute_device */
  (uint32_t)(sizeof(PJRT_LoadedExecutable_Destroy_Args)), /* sizeof.PJRT_LoadedExecutable_Destroy_Args */
  (uint32_t)(_Alignof(PJRT_LoadedExecutable_Destroy_Args)), /* alignof.PJRT_LoadedExecutable_Destroy_Args */
  (uint32_t)(PJRT_LoadedExecutable_Destroy_Args_STRUCT_SIZE), /* struct_size.PJRT_LoadedExecutable_Destroy_Args */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Destroy_Args, struct_size)), /* offsetof.PJRT_LoadedExecutable_Destroy_Args.struct_size */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Destroy_Args, extension_start)), /* offsetof.PJRT_LoadedExecutable_Destroy_Args.extension_start */
  (uint32_t)(offsetof(PJRT_LoadedExecutable_Destroy_Args, executable)), /* offsetof.PJRT_LoadedExecutable_Destroy_Args.executable */
  (uint32_t)(sizeof(PJRT_Buffer_Destroy_Args)), /* sizeof.PJRT_Buffer_Destroy_Args */
  (uint32_t)(_Alignof(PJRT_Buffer_Destroy_Args)), /* alignof.PJRT_Buffer_Destroy_Args */
  (uint32_t)(PJRT_Buffer_Destroy_Args_STRUCT_SIZE), /* struct_size.PJRT_Buffer_Destroy_Args */
  (uint32_t)(offsetof(PJRT_Buffer_Destroy_Args, struct_size)), /* offsetof.PJRT_Buffer_Destroy_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Buffer_Destroy_Args, extension_start)), /* offsetof.PJRT_Buffer_Destroy_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Buffer_Destroy_Args, buffer)), /* offsetof.PJRT_Buffer_Destroy_Args.buffer */
  (uint32_t)(sizeof(PJRT_Buffer_ToHostBuffer_Args)), /* sizeof.PJRT_Buffer_ToHostBuffer_Args */
  (uint32_t)(_Alignof(PJRT_Buffer_ToHostBuffer_Args)), /* alignof.PJRT_Buffer_ToHostBuffer_Args */
  (uint32_t)(PJRT_Buffer_ToHostBuffer_Args_STRUCT_SIZE), /* struct_size.PJRT_Buffer_ToHostBuffer_Args */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, struct_size)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, extension_start)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, src)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.src */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, host_layout)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.host_layout */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, dst)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.dst */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, dst_size)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.dst_size */
  (uint32_t)(offsetof(PJRT_Buffer_ToHostBuffer_Args, event)), /* offsetof.PJRT_Buffer_ToHostBuffer_Args.event */
  (uint32_t)(sizeof(PJRT_Event_Await_Args)), /* sizeof.PJRT_Event_Await_Args */
  (uint32_t)(_Alignof(PJRT_Event_Await_Args)), /* alignof.PJRT_Event_Await_Args */
  (uint32_t)(PJRT_Event_Await_Args_STRUCT_SIZE), /* struct_size.PJRT_Event_Await_Args */
  (uint32_t)(offsetof(PJRT_Event_Await_Args, struct_size)), /* offsetof.PJRT_Event_Await_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Event_Await_Args, extension_start)), /* offsetof.PJRT_Event_Await_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Event_Await_Args, event)), /* offsetof.PJRT_Event_Await_Args.event */
  (uint32_t)(sizeof(PJRT_Event_Destroy_Args)), /* sizeof.PJRT_Event_Destroy_Args */
  (uint32_t)(_Alignof(PJRT_Event_Destroy_Args)), /* alignof.PJRT_Event_Destroy_Args */
  (uint32_t)(PJRT_Event_Destroy_Args_STRUCT_SIZE), /* struct_size.PJRT_Event_Destroy_Args */
  (uint32_t)(offsetof(PJRT_Event_Destroy_Args, struct_size)), /* offsetof.PJRT_Event_Destroy_Args.struct_size */
  (uint32_t)(offsetof(PJRT_Event_Destroy_Args, extension_start)), /* offsetof.PJRT_Event_Destroy_Args.extension_start */
  (uint32_t)(offsetof(PJRT_Event_Destroy_Args, event)), /* offsetof.PJRT_Event_Destroy_Args.event */
  (uint32_t)(sizeof(PJRT_DeviceDescription_Id_Args)), /* sizeof.PJRT_DeviceDescription_Id_Args */
  (uint32_t)(_Alignof(PJRT_DeviceDescription_Id_Args)), /* alignof.PJRT_DeviceDescription_Id_Args */
  (uint32_t)(PJRT_DeviceDescription_Id_Args_STRUCT_SIZE), /* struct_size.PJRT_DeviceDescription_Id_Args */
  (uint32_t)(offsetof(PJRT_DeviceDescription_Id_Args, struct_size)), /* offsetof.PJRT_DeviceDescription_Id_Args.struct_size */
  (uint32_t)(offsetof(PJRT_DeviceDescription_Id_Args, extension_start)), /* offsetof.PJRT_DeviceDescription_Id_Args.extension_start */
  (uint32_t)(offsetof(PJRT_DeviceDescription_Id_Args, device_description)), /* offsetof.PJRT_DeviceDescription_Id_Args.device_description */
  (uint32_t)(offsetof(PJRT_DeviceDescription_Id_Args, id)), /* offsetof.PJRT_DeviceDescription_Id_Args.id */
};
_Static_assert(sizeof(lx_pjrt_layout_v1) == 992, "exact layout record size");
