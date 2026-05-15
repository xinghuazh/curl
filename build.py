
# -*- coding: utf-8 -*- 
# $Id: build.py 1801 2023-06-27 06:59:02Z zhangxh $
#

import os
import sys
import time
import platform

import io
import json
import threading
import subprocess
import shutil

import version
import arch

from pathlib import Path

#------------------------------------------------------------------------------
crossBuild = 0
ubuntuX86 = 0
ubuntuArm = 0
msvc = 0

generator = arch.TargetTripletGenerator
simple_triplet = generator.generate_compact_triplet(detailed_os=False)
compiler_target = generator.generate_custom_format(prefix="", suffix="", detailed_os=True)
_ARCH = generator.get_architecture()
_OS_TYPE = generator.get_os_type_simple()
_OS_FULL = generator.get_detailed_os_info()
_ARCH = "aarch64"
_OS_FULL="ubuntu2203"
_GCC_PREFIX = ""

__LARK2_SDK = 0
__HL60_SDK = 1
__PRODUCT_TYPE = __LARK2_SDK
#_GCC_PREFIX = "/opt/aarch64--glibc--stable-2022.03-1/bin/aarch64-linux-"
#exit(0)

#------------------------------------------------------------------------------
cwd = Path(os.getcwd())
'''
- cd d:\boost
- bootstrap.bat
- b2.exe install --prefix="d:/boost/build" toolset=msvc-14.2 address-model=64 --build-type=complete threading=multi

- cd d:\boost
- sh bootstrap.sh
- b2 install --prefix="/home/zhang/boost/build" address-model=64 threading=multi

# ------ boost ------
# project-config.jam
libraries = --with-program_options --with-system --with-filesystem --with-thread --with-iostreams ;

# msvc
./b2 runtime-link=static link=static --build-dir=d:/boost/msvc/temp install --prefix=d:/boost/msvc

# aarch64
./b2 runtime-link=static link=static --user-config=aarch64.jam --build-dir=/opt/boost/aarch64_ubu2203/temp install --prefix=/opt/boost/aarch64_ubu2203

# aarch64.jam
using gcc : arm : /opt/aarch64--glibc--stable-2022.03-1/bin/aarch64-linux-gcc ; 

# amd64
./b2 runtime-link=static link=static --user-config=amd64.jam --build-dir=/opt/boost/amd64_ubu2004/temp install --prefix=/opt/boost/amd64_ubu2004

# amd64.jam
using gcc : arm : gcc ; 

'''

#------------------------------------------------------------------------------
ubuntuSetupDir = "/opt/morelite/bin/mv2/bin"
if _OS_TYPE == "win":
  # set env
  msvc = 1
  cmd = "vcenv"
  os.system(cmd)
  print(f"os.system:{cmd}")
  
  qtDir = "d:/Qt/Qt5.12.9/5.12.9/msvc2015_64/lib/cmake/Qt5"
  boostDir = f"d:/boost/build"
  installDir = f"{cwd}/build"
else:
  # if _ARCH == "aarch64":
  #   ubuntuArm = 1
  # else:
  #   ubuntuX86 = 1
  # pass

  homeDir = os.path.expanduser("~")
  qtDir = f"{homeDir}/Qt5.12.8/5.12.8/gcc_64/lib/cmake/Qt5"
  boostDir = f"{homeDir}/boost/build"
  installDir = f"{cwd}/{_ARCH}-{_OS_FULL}" # 

print(f"qtDir: {qtDir}")
print(f"boostDir: {boostDir}")
print(f"ubuntuX86: {ubuntuX86}")
print(f"ubuntuArm: {ubuntuArm}")
#exit(0)
#

###############################################################################
def colorMessage(text):
  print(f"\033[0;37;43m {text} \033[0m")
  pass

###############################################################################
class mCBuildCmd:
  def __init__(self, ver="RelWithDebInfo"):
    self.ver = ver
    self.configExt = []
    self.buildExt = []
    self.installExt = []

    #
    self.useNinja = 0
    self.buildGraph = 0
    self.setSourceDir()
    pass

  def setInstallDir(self, dir):
    self.installDir = dir
    pass

  def setSourceDir(self, sourceDir=".", buildDir="."):
    self.sourceDir = sourceDir
    self.buildDir = buildDir
    pass

  def getConfigCmd(self):
    if  ubuntuX86 or ubuntuArm: # ubuntu
      gxx = "g++"
      gcc = "gcc"
      #gxx = f"aarch64-linux-gnu-g++"
      gxx = f"{_GCC_PREFIX}g++"
      gcc = f"{_GCC_PREFIX}gcc"
        
      if self.useNinja:
        cmd = f"sudo cmake {self.sourceDir} "
        cmd += f" -DCMAKE_CXX_COMPILER={gxx} "
        cmd += f" -DCMAKE_C_COMPILER={gcc} "
        cmd += f" -DCMAKE_SYSTEM_NAME=Linux "
        cmd += f" -DCMAKE_SYSTEM_PROCESSOR=aarch64 "
      else:
        cmd = f"sudo cmake {self.sourceDir} "
        cmd += f" -DCMAKE_CXX_COMPILER={gxx} "
        cmd += f" -DCMAKE_C_COMPILER={gcc} "
        pass

      cmd += f" -DCMAKE_BUILD_TYPE={self.ver} "
      cmd += f" -DBUILD_TESTING=OFF "
      cmd += f" -DCMAKE_INSTALL_PREFIX={self.installDir} "

      # sudo readelf -d libopencv_imgproc.so | grep PATH
      #--  0x000000000000001d (RUNPATH)            Library runpath: [/opt/morelite/mv2/ubuAmd64Rel/install/lib]
      cmd += f" -DCMAKE_INSTALL_RPATH=$ORIGIN:{self.installDir}:{ubuntuSetupDir} "
      #cmd += f" -DCMAKE_INSTALL_RPATH={ubuntuSetupDir} "
      #cmd += f" -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON"
    else: # windows
      if self.useNinja:
        cmd = f"cmake -G Ninja -S {self.sourceDir} -B {self.buildDir} "
      else:
        cmd = f"cmake -S {self.sourceDir} -B {self.buildDir} "

      #
      cmd += f" -DCMAKE_BUILD_TYPE={self.ver} "
      cmd += f" -DBUILD_TESTING=OFF "
      cmd += f" -DCMAKE_INSTALL_PREFIX={self.installDir} "
    pass

    #
    if ubuntuArm: # ubuntu
      print(f"ubuntuArm====={cmd}")
      pass
    elif ubuntuX86: # ubuntu
      print(f"ubuntuX86====={cmd}")
      pass
    else: # windows
      cmd += " -DCMAKE_CXX_FLAGS=\" /EHsc /openmp \" "
      cmd +=   " -DCMAKE_C_FLAGS=\" /EHsc /openmp \" "
      cmd += " -D__SSE4_2__=ON -D__SSE4_1__=ON -D__SSSE3__=ON -D__SSE3__=ON -D__SSE2__=ON -D__SSE__=ON "
      print(f"windows====={cmd}")
      pass

    cmd += " -D_CRT_SECURE_NO_WARNINGS=ON "
    cmd += " -D_SCL_SECURE_NO_WARNINGS=ON "
    cmd += " -D_ENABLE_EXTENDED_ALIGNED_STORAGE=ON "
    cmd += " -DCMAKE_INSTALL_MESSAGE=NEVER "
    cmd += " -DCMAKE_RULE_MESSAGES=OFF "
    cmd += " -DCMAKE_MESSAGE_LOG_LEVEL=NOTICE "

    #cmd += " -DEIGEN_NO_DEBUG=ON "
    #cmd += " -DEIGEN_DONT_ALIGN=ON "
    #cmd += " -DCMAKE_EXPORT_COMPILE_COMMANDS=ON " # debug out
    #cmd += " --trace-expand " # debug out

    if self.buildGraph:
      # https://www.graphviz.org/download/
      cmd += f" --graphviz=\"{self.buildDir}/top.dot\" "

    for ex in self.configExt:
      cmd += f" {ex} "
    return cmd

  def getBuildCmd(self):
    if ubuntuArm: # arm64
      cmd = "sudo make -j4 "
    elif ubuntuX86: # ubuntu
      cmd = "sudo make -j4 "
    else: # windows
      if self.useNinja:
        cmd = f"ninja -j 16 "
      else:
        cmd = f"cmake --build . --config={self.ver} "
    pass
    return cmd

  def getInstallCmd(self):
    if ubuntuArm: # arm64
      cmd = "sudo make install "
    elif ubuntuX86: # ubuntu
      cmd = "sudo make install "
    else: # windows
      if self.buildGraph:
        cmd = f"dot -Tpng -o \"{self.buildDir}/foo.png\" \"{self.buildDir}/top.dot\" "
        os.system(cmd)

      if self.useNinja:
        cmd = "ninja install "
      else:
        cmd = f"cmake --install . --config={self.ver} --prefix=\"{self.installDir}\" "
    pass
    return cmd

###############################################################################
class mCFlowCtrl:
  def __init__(self, sourceRoot="d:/mv2", ver="RelWithDebInfo"):
    self.sourceRoot = sourceRoot
    self.ver = ver
    self.logTxt = f"{self.sourceRoot}/bb.txt"

    #
    self.bc = mCBuildCmd(ver=self.ver)
    self.cacheRoot = 0
    pass

  def setInstallDir(self, dir):
    self.installDir = dir
    if not os.path.isdir(self.installDir):
      os.makedirs(self.installDir)

    self.cacheRoot = f"{self.installDir}/../cache"
    if not os.path.isdir(self.cacheRoot):
      os.makedirs(self.cacheRoot)
    pass
  
  def getCacheRoot(self):
    return self.cacheRoot, self.sourceRoot

  def getInstallDir(self):
    return self.installDir

  def clearArgv(self):
    self.bc.configExt = []
    self.bc.buildExt = []
    self.bc.installExt = []

    self.bc.useNinja = 0
    pass

  def resetLog(self):
    file = open(self.logTxt, 'w')
    file.close()
    pass

  def appendLog(self, text):
    line = f"{text}\n"

    file = open(self.logTxt, 'a')
    file.write(line)
    file.close()
    pass

  def enableNinja(self, enable):
    self.bc.useNinja = enable
    pass

  def appendArgv(self, arg, stage="config"):
    if stage == "config":
      self.bc.configExt.append(arg)
      return
      
    if stage == "build":
      self.bc.buildExt.append(arg)
      return
    
    if stage == "install":
      self.bc.installExt.append(arg)
      return

    pass

  def renameDir(self, dir):
    for i in range(1, 1000):
      fullDir = f"{dir}.x{i}"
      if os.path.exists(fullDir):
        continue

      os.renames(dir, fullDir)
      print(f"rename dir:[{dir}] to [{fullDir}] ")
      break
    pass

  def buildSubDir(self, dir, sourceDir=0, buildDir=0, clean=0):
    _buildDir = buildDir;
    if buildDir == 0:
      _buildDir = f"{self.cacheRoot}/{dir}"
      
    if sourceDir: #os.path.isabs(dir):
      _sourceDir = sourceDir
    else:
      _sourceDir = f"{self.sourceRoot}/{dir}"
    os.chdir(_sourceDir)
    print(os.getcwd())

    self.appendLog("\n")
    self.appendLog(f"# {dir}")

    # clean
    if clean and os.path.exists(_buildDir):
      self.renameDir(_buildDir)
      pass

    if not os.path.exists(_buildDir):
      os.makedirs(_buildDir)

    os.chdir(_buildDir)
    text = f"# >>>cwd>>> {os.getcwd()}\n# >>>chdir>> {_buildDir}"
    print(text)
    self.appendLog(text)

    # init
    self.bc.setInstallDir(self.installDir)
    self.bc.setSourceDir(sourceDir=_sourceDir, buildDir=_buildDir)

    # config
    cmd = self.bc.getConfigCmd()
    colorMessage(f"do config: {cmd}")
    os.system(cmd)
    self.appendLog(cmd)

    # build
    cmd = self.bc.getBuildCmd()
    colorMessage(f"do build: {cmd}")
    os.system(cmd)
    self.appendLog(cmd)

    # install
    cmd = self.bc.getInstallCmd()
    colorMessage(f"do install: {cmd}")
    os.system(cmd)
    self.appendLog(cmd)
    
    # reset cwd
    os.chdir(self.sourceRoot)
    colorMessage(f"getcwd: {cmd}")
    pass

###############################################################################
def buildLibs(ver="Release", sub="all"):
  print(os.name)
  cwd = os.getcwd()

  flow = mCFlowCtrl(sourceRoot=cwd, ver=ver)
  if _OS_TYPE == "win":
    installDir = f"{cwd}/build/install"
    if (ver == "Debug"):
      installDir = f"{cwd}/debug/install"
    pass
    flow.setInstallDir(installDir)
  else:
    dd = f"{cwd}/{_ARCH}-{_OS_FULL}.rel/install"
    if (ver == "Debug"):
      dd = f"{cwd}/{_ARCH}-{_OS_FULL}.dbg/install"
    flow.setInstallDir(dd)
  installDir = flow.getInstallDir()
  flow.resetLog()

  # 1.glog - 0.6.0
  if sub == "all" or sub == "glog":
    # 3rdParty\glog\CMakeLists.txt :: HOMEPAGE_URL (delete)
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DCMAKE_VERBOSE_MAKEFILE=ON")
    flow.buildSubDir("3rdParty/glog")
    #return

  # 2.gflags - 2.2.0
  if sub == "all" or sub == "gflags":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("3rdParty/gflags")

  # 3.lz4 - 1.9.4
  if sub == "all" or sub == "lz4":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DBUILD_SHARED_LIBS=OFF")
    flow.appendArgv("-DBUILD_STATIC_LIBS=ON")
    flow.buildSubDir("3rdParty/lz4/build/cmake")
  #return

  # 6.eigen - 3.4.0
  if sub == "all" or sub == "eigen":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DUSE_SYSTEM_boost=OFF")
    flow.buildSubDir("3rdParty/eigen")

  # 18.hdf5 - 1.14.3
  # https://github.com/HDFGroup/hdf5/tree/hdf5_1_14_3
  if sub == "all" or sub == "hdf5":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DBUILD_SHARED_LIBS=ON")
    flow.appendArgv("-DBUILD_STATIC_LIBS=OFF")
    flow.appendArgv("-DHDF5_BUILD_EXAMPLES=OFF")
    flow.appendArgv("-DHDF5_BUILD_HL_LIB=OFF")
    flow.appendArgv("-DHDF5_BUILD_TOOLS=OFF")
    flow.appendArgv("-DHDF5_BUILD_UTILS=OFF")
    flow.appendArgv("-DHDF5_ENABLE_ALL_WARNINGS=OFF")
    flow.appendArgv("-DHDF5_BUILD_CPP_LIB=OFF")
    flow.appendArgv("-DHDF5_ENABLE_SZIP_ENCODING=OFF")
    flow.appendArgv("-DHDF5_ENABLE_SZIP_SUPPORT=OFF")
    flow.appendArgv("-DHDF5_ENABLE_Z_LIB_SUPPORT=OFF")
    flow.buildSubDir("3rdParty/hdf5")

  # 7.flann - 1.9.2
  # arm64 ===> apt-get install -y libflann-dev
  if sub == "all" or sub == "flann":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DBUILD_PYTHON_BINDINGS=OFF")
    flow.appendArgv("-DBUILD_MATLAB_BINDINGS=OFF")
    flow.appendArgv("-DBUILD_EXAMPLES=OFF")
    flow.appendArgv("-DBUILD_TESTS=OFF")
    flow.appendArgv("-DBUILD_DOC=OFF")
    flow.appendArgv("-DUSE_OPENMP=OFF")
    # flow.appendArgv("-DUSE_SYSTEM_boost=True")
    flow.buildSubDir("3rdParty/flann")

  # 9.vtk - 9.2.6
  print(f"crossBuild:{crossBuild}--sub:{sub}")
  if (crossBuild == 0) and (sub == "all" or sub == "vtk"):
    flow.clearArgv()
    flow.enableNinja(1)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv(f"-DVTK_QT_VERSION=5")
    flow.appendArgv(f"-DQT_QMAKE_EXECUTABLE={qtDir}/bin/qmake")
    flow.appendArgv(f"-DQt5_DIR={qtDir}/lib/cmake/Qt5")
    flow.appendArgv(f"-DQt5Core_DIR={qtDir}/lib/cmake/Qt5Core")
    flow.appendArgv(f"-DQt5Gui_DIR={qtDir}/lib/cmake/Qt5Gui")
    flow.appendArgv(f"-DQt5Widgets_DIR={qtDir}/lib/cmake/Qt5Widgets")
    flow.appendArgv(f"-DCMAKE_PREFIX_PATH={qtDir} ")
    flow.appendArgv(f"-DUSE_SYSTEM_qt5=False")
    flow.appendArgv(f"-DVTK_GROUP_ENABLE_Qt=YES")
    flow.appendArgv(f"-DVTK_MODULE_ENABLE_VTK_GUISupportQt=YES")
    flow.appendArgv(f"-DVTK_MODULE_ENABLE_VTK_ViewQt=YES")
    flow.appendArgv(f"-DVTK_VERSIONED_INSTALL=OFF")
    flow.appendArgv(f"-DVTK_BUILD_EXAMPLES=OFF")
    flow.appendArgv(f"-DVTK_ENABLE_WRAPPING=OFF")
    flow.appendArgv(f"-DVTK_ENABLE_REMOTE_MODULES=OFF")
    #if ubuntuX86 or ubuntuArm:
    if ubuntuArm:
      # flow.appendArgv("-DOPENGL_gl_LIBRARY=\"/usr/aarch64-linux-gnu/lib/libGL.so\" ")
      # flow.appendArgv("-DOPENGL_glu_LIBRARY=\"/usr/aarch64-linux-gnu/lib/libGLU.so\" ")
      # flow.appendArgv("-DOPENGL_glx_LIBRARY=\"/usr/aarch64-linux-gnu/lib/libGLX.so\" ")
      # flow.appendArgv("-DOPENGL_headers_PATH=\"/usr/aarch64-linux-gnu/include\" ")
      # flow.appendArgv("-DVTK_OPENGL_HAS_OSMESA=OFF ")
      # flow.appendArgv("-DHAVE_OPENGL_GLX_H=1 ")
      # flow.appendArgv("-DHAVE_OPENGL_GL_H=1 ")
      flow.appendArgv("-DVTK_USE_X=OFF ")
      flow.appendArgv("-DVTK_NO_OPENGL=ON ")
      flow.appendArgv("-DVTK_OPENGL_HAS_EGL=ON ")
      flow.appendArgv("-DCMath_pow=1 ")
      flow.appendArgv("-DCMath_found=TRUE ")
      flow.appendArgv("-DH5_PRINTF_LL_TEST_RUN=0 ")
      #flow.appendArgv("-DVTK_MODULE_ENABLE_VTK_tiff=NO ")
      flow.appendArgv("-DVTK_MODULE_ENABLE_VTK_hdf5=NO ")
      flow.appendArgv("-DVTK_MODULE_ENABLE_VTK_sqlite=NO ")
      flow.appendArgv("-DVTK_MODULE_ENABLE_VTK_GUISupportQtSQL=NO ")
      flow.appendArgv("-DModule_vtkRenderingOpenGL2=OFF ")
      flow.appendArgv("-DModule_vtkRenderingContextOpenGL2=OFF ")
      flow.appendArgv("-DModule_vtkRenderingVolumeOpenGL2=OFF ")
      flow.appendArgv("-DModule_vtkRenderingOpenGL2=OFF ")
      flow.appendArgv("-DVTK_REQUIRE_LARGE_FILE_SUPPORT_EXITCODE=0 ")
      flow.appendArgv("-DHAVE_POSIX_MEMALIGN_EXITCODE=0 ")
      flow.appendArgv("-DHAVE_MM_MALLOC_EXITCODE=0 ")
    if ubuntuX86:
      flow.appendArgv("-DCMAKE_EXE_LINKER_FLAGS=\"-lm\" ")
      flow.appendArgv("-DVTK_MODULE_ENABLE_VTK_hdf5=NO ")
    #flow.appendArgv("-DVTK_ENABLE_REMOTE_MODULES=OFF")
    #flow.appendArgv("-DVTK_ENABLE_WRAPPING=OFF")
    #flow.appendArgv("-DVTK_ENABLE_LOGGING=OFF")
    flow.buildSubDir("3rdParty/vtk")

  # 10.zlib - 1.2.12
  if sub == "all" or sub == "zlib":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("3rdParty/zlib")

  # 11.libpng
  if sub == "all" or sub == "libpng":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("3rdParty/libpng")

  # 12.qhull - 7.3.2
  if sub == "all" or sub == "qhull":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("3rdParty/qhull")

  # 14.pcap - 1.10
  if msvc and (sub == "all" or sub == "pcap"):
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    #flow.appendArgv("-DCMAKE_POSITION_INDEPENDENT_CODE=ON")
    flow.appendArgv("-DHAVE_OPENSSL=OFF")
    if ubuntuArm or ubuntuX86:
      flow.appendArgv("-DPCAP_TYPE=linux")
      flow.appendArgv("-DBUILD_WITH_LIBNL=OFF")
    else:
      #flow.appendArgv("-DPCAP_TYPE=null")
      flow.appendArgv("-DPCAP_TYPE=null")
    flow.buildSubDir("3rdParty/pcap")

    #
    cwd = os.getcwd()
    dir = f"{cwd}/3rdParty/winpcap/src/Lib"
    colorMessage(f"{dir}")
    # shutil.copy2(f"{dir}/wpcap.lib", f"{installDir}/lib")
    # shutil.copy2(f"{dir}/Packet.lib", f"{installDir}/lib")
    # shutil.copy2(f"{dir}/wpcap.dll", f"{installDir}/bin")
    # shutil.copy2(f"{dir}/Packet.dll", f"{installDir}/bin")

  # 13.pcl - 1.13
  if sub == "all" or sub == "pcl":
    # .\3rd\pcl\cmake\pcl_options.cmake
    flow.clearArgv()
    flow.enableNinja(1)
    flow.appendArgv("-Wno-dev ")
    # flow.appendArgv("-DBUILD_CUDA=ON")
    # flow.appendArgv("-DWITH_CUDA=ON")
    # flow.appendArgv("-DBUILD_GPU=ON")
    # flow.appendArgv("-DBUILD_cuda_apps=ON")
    # flow.appendArgv("-DBUILD_cuda_io=ON")
    flow.appendArgv("-DCMAKE_POSITION_INDEPENDENT_CODE=ON")
    if (ver == 'Release'):
      if ubuntuArm or ubuntuX86:
        flow.appendArgv("-DPCL_SHARED_LIBS=OFF")
      else:
        flow.appendArgv("-DPCL_SHARED_LIBS=OFF")
        
      flow.appendArgv("-DBUILD_SHARED_LIBS=OFF")
      flow.appendArgv("-DBUILD_STATIC_LIBS=ON")
    if (ver == 'Debug'):
      flow.appendArgv("-DPCL_SHARED_LIBS=OFF")
      flow.appendArgv("-DBUILD_SHARED_LIBS=OFF")
      flow.appendArgv("-DBUILD_STATIC_LIBS=ON")

    if ubuntuArm:
      #boostDir = "/home/lightic/boost/build"
      flow.appendArgv("-DHAVE_POSIX_MEMALIGN_EXITCODE=0 ")
      flow.appendArgv("-DHAVE_MM_MALLOC_EXITCODE=0 ")
      pass
    if ubuntuArm or ubuntuX86:
      #boostDir = "/home/lightic/boost/build"
      flow.appendArgv(f"-DBoost_NO_SYSTEM_PATHS=ON")
      flow.appendArgv(f"-DUSE_SYSTEM_boost=False")
      flow.appendArgv(f"-DBoost_DIR=\"{boostDir}/lib/cmake/Boost-1.76.0\"")
      flow.appendArgv(f"-DBOOST_ROOT=\"{boostDir}/lib/cmake\"")
      flow.appendArgv(f"-DBOOST_INCLUDEDIR=\"{boostDir}/include\"")
      flow.appendArgv(f"-DBoost_INCLUDE_DIR=\"{boostDir}/include\"")
      flow.appendArgv(f"-DBOOST_LIBRARYDIR=\"{boostDir}/lib\"")
      flow.appendArgv(f"-DBoost_LIBRARY_DIRS=\"{boostDir}/lib\"")
      flow.appendArgv(f"-DBoost_USE_STATIC_RUNTIME=ON")
      
      #flow.appendArgv("-fPIC")
      pass
    else:
      flow.appendArgv("-DUSE_SYSTEM_qt5=False")
      flow.appendArgv("-DUSE_SYSTEM_boost=True")
      pass

    flow.appendArgv(f"-DQT_QMAKE_EXECUTABLE={qtDir}/bin/qmake")
    flow.appendArgv(f"-DQt5_DIR={qtDir}/lib/cmake/Qt5")
    flow.appendArgv(f"-DCMAKE_PREFIX_PATH={qtDir} ")
    flow.appendArgv(f"-DVTK_DIR={flow.getInstallDir()}/lib/cmake/vtk")
    flow.appendArgv(f"-DUSE_SYSTEM_qt5=False")

    if ubuntuArm or ubuntuX86:
      flow.appendArgv("-DWITH_VTK=OFF")
      flow.appendArgv("-DWITH_OPENGL=OFF")
      pass

    flow.appendArgv("-DWITH_OPENNI=OFF")
    flow.appendArgv("-DWITH_OPENNI2=OFF")
    flow.appendArgv("-DWITH_PCAP=OFF")
    
    if ubuntuArm:
      pass
    elif ubuntuX86:
      pass
    else:
      flow.appendArgv("-D_WINDOWS=ON")
      flow.appendArgv("-D_WIN32_WINNT=0x0601")
      pass
    #flow.appendArgv("-DPCL_ONLY_CORE_POINT_TYPES=ON")
    flow.appendArgv("-DBUILD_2d=OFF")
    flow.appendArgv("-DBUILD_octree=ON") # common
    flow.appendArgv("-DBUILD_kdtree=ON") # common # flann
    
    flow.appendArgv("-DBUILD_io=ON") # common octree # boost eigen
    flow.appendArgv("-DBUILD_gpu=OFF") # NONE
    flow.appendArgv("-DBUILD_geometry=OFF") # common
    flow.appendArgv("-DBUILD_visualization=OFF") # common io kdtree geometry search octree # vtk # openni openni2 ensenso davidSDK dssdk rssdk
    flow.appendArgv("-DBUILD_surface=OFF")
    flow.appendArgv("-DBUILD_search=OFF") # common kdtree octree # flann
    flow.appendArgv("-DBUILD_segmentation=OFF") # common geometry search sample_consensus kdtree octree features filters ml
    flow.appendArgv("-DBUILD_sample_consensus=OFF") # common search
    flow.appendArgv("-DBUILD_registration=OFF") # common octree kdtree search sample_consensus features filters
    flow.appendArgv("-DBUILD_range_image=OFF")
    flow.appendArgv("-DBUILD_ml=OFF") # common
    flow.appendArgv("-DBUILD_people=OFF") # common kdtree search sample_consensus filters io visualization geometry segmentation octree
    flow.appendArgv("-DBUILD_stereo=OFF") # common io
    flow.appendArgv("-DBUILD_outofcore=OFF") # common io filters octree visualization
    flow.appendArgv("-DBUILD_EXAMPLES=OFF")
    flow.appendArgv("-DBUILD_tools=OFF")
    flow.buildSubDir("3rdParty/pcl")

  # 15.opencv - 3.4
  if not ubuntuArm and not ubuntuX86 and (sub == "all" or sub == "opencv"):
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DBUILD_EXAMPLES=OFF")
    flow.appendArgv("-DBUILD_TESTS=OFF")
    flow.appendArgv("-DBUILD_PERF_TESTS=OFF")
    flow.appendArgv("-DBUILD_JAVA=OFF")
    flow.appendArgv("-DBUILD_opencv_apps=OFF")
    flow.appendArgv("-DBUILD_opencv_calib3d=OFF")
    flow.appendArgv("-DBUILD_opencv_dnn=OFF")
    flow.appendArgv("-DBUILD_opencv_flann=OFF")
    flow.appendArgv("-DBUILD_opencv_ml=OFF")
    flow.appendArgv("-DBUILD_opencv_python3=OFF")
    flow.appendArgv("-DCPU_BASELINE_FLAGS=OFF")
    
    flow.buildSubDir("3rdParty/opencv")

  # 16.pugixml - 1.14
  # https://github.com/zeux/pugixml/tree/v1.14
  if sub == "all" or sub == "pugixml":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    #flow.buildSubDir("3rdParty/pugixml")

  # 17.sqlite3 - 3.46
  # https://github.com/alex85k/sqlite3-cmake
  if sub == "all" or sub == "sqlite3":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("3rdParty/sqlite3")

  # 18.libpcap - 1.10
  # https://github.com/the-tcpdump-group/libpcap
  if (not msvc) and (sub == "all" or sub == "libpcap"):
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-DBUILD_WITH_LIBNL=OFF")
    flow.appendArgv("-DBUILD_SHARED_LIBS=OFF")
    #flow.appendArgv("-DENABLE_REMOTE=OFF")
    flow.appendArgv("-DDISABLE_RDMA=ON")
    #flow.appendArgv("-DDISABLE_TC=ON")
    #flow.appendArgv("-DDISABLE_AIRPCAP=ON")
    #flow.appendArgv("-DPCAP_TYPE=null")
    flow.buildSubDir("3rdParty/libpcap")

  # 19.libcurl
  # https://github.com/curl/curl/tree/curl-8_20_0
  if sub == "all" or sub == "libcurl":
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    flow.appendArgv("-D BUILD_STATIC_LIBS=ON")
    flow.appendArgv("-D BUILD_SHARED_LIBS=OFF")
    flow.appendArgv("-D CURLPP_STATIC_CRT=ON")
    flow.appendArgv("-D CURL_USE_LIBPSL=OFF")
    flow.appendArgv("-D CURL_DISABLE_LDAP=ON")
    flow.appendArgv("-D CURL_ZSTD=OFF")
    flow.appendArgv("-D CURL_ZLIB=OFF")
    flow.appendArgv("-D BUILD_TESTING=OFF")
    flow.appendArgv("-D BUILD_EXAMPLES=OFF")
    flow.appendArgv("-D BUILD_CURL_EXE=OFF")
    flow.buildSubDir("3rdParty/libcurl")

  # end
  os.chdir(cwd)
  return installDir


###############################################################################
def buildSdks(ver="Release", sub="all"):
  print(os.name)
  cwd = os.getcwd()

  flow = mCFlowCtrl(sourceRoot=cwd, ver=ver)
  if _OS_TYPE == "win":
    installDir = f"{cwd}/build/install"
    if (ver == "Debug"):
      installDir = f"{cwd}/debug/install"
    pass
    flow.setInstallDir(installDir)
  else:
    dd = f"{cwd}/{_ARCH}-{_OS_FULL}.rel/install"
    if (ver == "Debug"):
      dd = f"{cwd}/{_ARCH}-{_OS_FULL}.dbg/install"
    flow.setInstallDir(dd)
  installDir = flow.getInstallDir()
  flow.resetLog()

  # sdk
  if sub == "all" or sub == "sdk":
    # sync
    sdkDir = f"{cwd}/sdk"
    files = [
      [f"{cwd}/plugin/msysApi.h",    f"{sdkDir}/include"],
      [f"{cwd}/plugin/msysError.h",  f"{sdkDir}/include"],
      [f"{cwd}/plugin/msysExport.h", f"{sdkDir}/include"],
      #[f"{cwd}/plugin/msysRegs.h",   f"{sdkDir}/include"],
    ]
    copyFiles(files)

    #
    flow.clearArgv()
    flow.enableNinja(0)
    flow.appendArgv("-Wno-dev ")
    if ubuntuArm or ubuntuX86:
      #boostDir = "/home/lightic/boost/build"
      flow.appendArgv(f"-DBoost_NO_SYSTEM_PATHS=ON")
      flow.appendArgv(f"-DUSE_SYSTEM_boost=False")
      flow.appendArgv(f"-DBoost_DIR=\"{boostDir}/lib/cmake/Boost-1.76.0\"")
      flow.appendArgv(f"-DBOOST_ROOT=\"{boostDir}/lib/cmake\"")
      flow.appendArgv(f"-DBOOST_INCLUDEDIR=\"{boostDir}/include\"")
      flow.appendArgv(f"-DBoost_INCLUDE_DIR=\"{boostDir}/include\"")
      flow.appendArgv(f"-DBOOST_LIBRARYDIR=\"{boostDir}/lib\"")
      flow.appendArgv(f"-DBoost_LIBRARY_DIRS=\"{boostDir}/lib\"")
      flow.appendArgv(f"-DBoost_USE_STATIC_RUNTIME=ON")
      
      #flow.appendArgv("-fPIC")
      pass
    else:
      flow.appendArgv("-DUSE_SYSTEM_qt5=False")
      flow.appendArgv("-DUSE_SYSTEM_boost=True")
      pass
    
    flow.appendArgv(f"-D__PRODUCT_TYPE={__PRODUCT_TYPE}")
    flow.appendArgv(f"-D__BUILD_CROSS={crossBuild}")
    #flow.appendArgv("-DEIGEN_MAX_ALIGN_BYTES=16")
    
    # 不同的产品分别存档
    cacheRoot, sourceRoot = flow.getCacheRoot()
    if __PRODUCT_TYPE == __HL60_SDK:
      _sourceDir = f"{sourceRoot}/sdk"
      _buildDir = f"{cacheRoot}/sdk-hl60"
    else:
      _sourceDir = f"{sourceRoot}/sdk"
      _buildDir = f"{cacheRoot}/sdk-lark2"
    
    flow.buildSubDir("sdk", _sourceDir, _buildDir)

  # sdk-xiaomi
  if 0: # sub == "all" or sub == "sdk-xiaomi":
    flow.clearArgv()
    flow.enableNinja(0)
    #flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("sdk-xiaomi")

  # demo
  if (sub == "all" or sub == "demo"):
    flow.clearArgv()
    flow.enableNinja(0)
    #flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("sdk/demo")

  # forward
  if (sub == "all" or sub == "forward"):
    flow.clearArgv()
    flow.enableNinja(0)
    #flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("sdk/forward")

  # emb
  if (sub == "all" or sub == "emb"):
    flow.clearArgv()
    flow.enableNinja(0)
    #flow.appendArgv("-Wno-dev ")
    flow.buildSubDir("emb")

  # end
  os.chdir(cwd)
  return installDir

#------------------------------------------------------------------------------
def buildAll(ver="Release", sub="all"):
  buildLibs(ver, sub)
  buildSdks(ver, sub)

#------------------------------------------------------------------------------
def copyFiles(files):
  for src, dst in files:
    src = os.path.abspath(src)
    dst = os.path.abspath(dst)
    print(f"copy {src} --- {dst}")
    p = Path(src)
    if not p.is_file():
      colorMessage(f"source: {src} not exist")
      continue

    # check timestamp
    timestamp1 = os.path.getmtime(src)
    timestamp2 = os.path.getmtime(dst) if os.path.exists(dst) else None
    if timestamp2 is None or abs(timestamp1 - timestamp2) > 0.001:  # 
      if msvc:
        shutil.copy2(src, dst)
      else:
        cmd = f"sudo cp {src} {dst}"
        os.system(cmd)
      pass
  pass

#------------------------------------------------------------------------------
def packSdk(buildDir, tag):
  cwd = os.getcwd()
  sdkDir = f"{cwd}/sdk"
  
  # pyd
  os.chdir(sdkDir)
  if _OS_TYPE == "win":
    cmd = f"python setupPy.py build_ext --inplace"
  else:
    cmd = f"python3 setupPy.py build_ext --inplace"
  print(f"{cmd}")
  os.system(cmd)

  # doxygen
  if _OS_TYPE == "win":
    cmd = f"doxygen"
    os.system(cmd)
    print(f"{cmd}")

  # headers
  files = [
    [f"{sdkDir}/include/msysExport.h", f"{sdkDir}/version/include"],
    [f"{sdkDir}/include/msysError.h",  f"{sdkDir}/version/include"],
    [f"{sdkDir}/include/msysApi.h",    f"{sdkDir}/version/include"],
    [f"{sdkDir}/include/msysRegs.h",   f"{sdkDir}/version/include"],
    
    # lib
    [f"{buildDir}/bin/libmoreSDK.so", f"{sdkDir}/bin"],
    [f"{buildDir}/bin/libmoreSDK.so", f"{sdkDir}/version/bin"],
    #[f"{buildDir}/libpcap.so.1", f"{sdkDir}/bin"],
    #[f"{buildDir}/libpcap.so.1", f"./version/bin"],
    
    # bin
    [f"{buildDir}/bin/sdkdemo", f"{sdkDir}/bin"],
    [f"{buildDir}/bin/sdkdemo", f"{sdkDir}/version/bin"],
    [f"{buildDir}/bin/sdkforward", f"{sdkDir}/bin"],
    [f"{buildDir}/bin/sdkforward", f"{sdkDir}/version/bin"],
    
    # src
    [f"{sdkDir}/demo/app.cpp",        f"{sdkDir}/version/demo"],
    [f"{sdkDir}/demo/app.h",          f"{sdkDir}/version/demo"],
    [f"{sdkDir}/demo/CMakeLists.txt", f"{sdkDir}/version/demo"],
    
    # py
    [f"{sdkDir}/py/pyDemo1.py", f"{sdkDir}/version/py"],
    [f"{sdkDir}/py/pyDemo2.py", f"{sdkDir}/version/py"],
    [f"{sdkDir}/py/pyDemo3.py", f"{sdkDir}/version/py"],
    [f"{sdkDir}/sdkPy.cp39-win_amd64.pyd",   f"{sdkDir}/bin"],
    [f"{sdkDir}/sdkPy.cp39-win_amd64.pyd",   f"{sdkDir}/version/py"],
    [f"{sdkDir}/sdkPy.cp311-win_amd64.pyd",   f"{sdkDir}/bin"],
    [f"{sdkDir}/sdkPy.cp311-win_amd64.pyd",   f"{sdkDir}/version/py"],
    [f"{sdkDir}/sdkPy.cpython-38-x86_64-linux-gnu.so", f"{sdkDir}/version/py"],

    # docs
    [f"{sdkDir}/readme.md", f"{sdkDir}/version"],
    [f"{sdkDir}/releaseNotes.md", f"{sdkDir}/version"],
    [f"{sdkDir}/moreSDK.chm", f"{sdkDir}/version"],
    ]
  copyFiles(files)
  
  if msvc:
    files2 = [
      # lib
      [f"{buildDir}/bin/moreSDK.dll", f"{sdkDir}/bin"],
      [f"{buildDir}/bin/moreSDK.dll", f"{sdkDir}/version/bin"],
      # [f"{sdkDir}/bin/sdkdemo.exe", f"{sdkDir}/bin"],
      [f"{sdkDir}/bin/sdkdemo.exe", f"{sdkDir}/version/bin"],
      # [f"{sdkDir}/bin/sdkforward.exe", f"{sdkDir}/bin"],
      [f"{sdkDir}/bin/sdkforward.exe", f"{sdkDir}/version/bin"],
    
      [f"{buildDir}/lib/moreSDK.lib", f"{sdkDir}/lib"],
      [f"{buildDir}/lib/moreSDK.lib", f"{sdkDir}/version/lib"],
      
      [f"{sdkDir}/releaseNotes.md", f"{sdkDir}/version"],
      
      [f"{sdkDir}/doxygen/html/moreSDK.chm", f"{sdkDir}/moreSDK.chm"],
      [f"{sdkDir}/moreSDK.chm", f"{sdkDir}/version"],
    ]
    copyFiles(files2)
  
  # restore
  os.chdir(cwd)
  pass

  #------------------------------------------------------------------------------
  # pack
  revision = version.e.SVN_VerID.value
  print(f"svn version: {revision}")
  target = f"{sdkDir}/moreSDK-v2.0.{revision}-{tag}.tar.gz"
  cmd = f"tar -zcf {target} -C {sdkDir}/version ."
  print(cmd)
  os.system(cmd)
  pass

#------------------------------------------------------------------------------
def buildNative():
  global crossBuild
  global _ARCH
  global _OS_FULL
  global _GCC_PREFIX
  global ubuntuArm
  global ubuntuX86
  global boostDir

  crossBuild = 0
  _ARCH = generator.get_architecture()
  _OS_TYPE = generator.get_os_type_simple()
  _OS_FULL = generator.get_detailed_os_info()
  _GCC_PREFIX = "/usr/bin/"
  _GCC_PREFIX = ""

  if _OS_TYPE == "win":
    cmd = "vcenv.bat"
    os.system(cmd)
    pass
  else:
    if _ARCH == "aarch64":
      ubuntuArm = 1
    else:
      ubuntuX86 = 1
    boostDir = f"/opt/boost/amd64_ubu2004"

  print(f"_ARCH:{_ARCH}----------")
  print(f"_OS_TYPE:{_OS_TYPE}---------------------")
  print(f"_OS_FULL:{_OS_FULL}---------------------")
  print(f"ubuntuArm:{ubuntuArm}---------------------")
  print(f"ubuntuX86:{ubuntuX86}---------------------")
  #installDir = buildAll(ver="Release", sub="libpcap")
  
  #installDir = buildLibs(ver="Release", sub="all")
  
  global __PRODUCT_TYPE
  __PRODUCT_TYPE = __LARK2_SDK
  installDir = buildSdks(ver="Release", sub="all")
  packSdk(installDir, f"{compiler_target}")
  
  __PRODUCT_TYPE = __HL60_SDK
  installDir = buildSdks(ver="Release", sub="all")
  packSdk(installDir, f"{compiler_target}-FR60")
  pass

#------------------------------------------------------------------------------
def buildCross(_arch="aarch64", _os="ubuntu2203", header=0):
  global crossBuild
  global _ARCH
  global _OS_FULL
  global _GCC_PREFIX
  global ubuntuArm
  global ubuntuX86
  global boostDir

  crossBuild = 1
  _ARCH = _arch
  _OS_FULL = _os
  _GCC_PREFIX = "/opt/aarch64--glibc--stable-2022.03-1/bin/aarch64-linux-"
  ubuntuArm = 1
  ubuntuX86 = 0
  boostDir = f"/opt/boost/aarch64_ubu2203"

  installDir = buildAll(ver="Release", sub="all")
  packSdk(installDir, f"aarch64-glibc-2203-cross_compile")
  pass

#------------------------------------------------------------------------------
if __name__ == '__main__':
  #normalBuild()
  buildNative()
  #buildCross()
  #buildAll(ver="Debug", sub="sqlite3")
  #buildAll(ver="Release", sub="all")
  #buildAll(ver="Debug", sub="all")
  #buildAll(ver="Release", sub="leveldb")
  #buildUt1()
  #buildUt2()


