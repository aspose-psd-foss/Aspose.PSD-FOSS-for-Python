from datetime import datetime
from aspose_psd_foss.properties.assemblyconstants import AssemblyConstants


class BuildVersionInfo:
    ASSEMBLY_VERSION = AssemblyConstants.AssemblyVersion
    FILE_VERSION = AssemblyConstants.FileVersion
    PRODUCT = AssemblyConstants.Product
    PRODUCT_MAJOR = AssemblyConstants.ProductMajor
    PRODUCT_MINOR = AssemblyConstants.ProductMinor
    RELEASE_DATE = datetime.fromisoformat(AssemblyConstants.ReleaseDate)

    # C# style members
    AssemblyVersion = ASSEMBLY_VERSION
    FileVersion = FILE_VERSION
    Product = PRODUCT
    ProductMajor = PRODUCT_MAJOR
    ProductMinor = PRODUCT_MINOR
    ReleaseDate = RELEASE_DATE
