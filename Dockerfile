# force_push (Heins and Schoellig, "Force Push: Robust Single-Point Pushing With Force Feedback", RA-L 2024)
# Simulation experiments in PyBullet, headless, CPU only. ROS 1 Noetic is needed because the Python packages
# force_push and mobile_manipulation_central import rospy, rospkg and message packages; no ROS node runs.
#
# Build:   docker build -t force-push-demo .
# Demo:    docker run --rm --cpus=3 --memory=24g force-push-demo
#          16 of the 243 scenarios of every case of Fig. 6 and 7, compared with the curves of the paper (about 9 min)
# Full:    add  -e FULL=1  (all 1458 scenarios, about 2 h on 3 cores); other options: see docker/run_demo.sh
#          keep the results: add  -v <out>:/out -e FORCE_PUSH_OUT=/out   (<out> writable by uid 1000)
FROM ros:noetic-ros-core-focal

ENV DEBIAN_FRONTEND=noninteractive

# The image's ROS apt source (snapshots.ros.org) answers 403: use packages.ros.org with the current ROS key.
RUN rm -f /etc/apt/sources.list.d/ros1-snapshots.list \
    && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
       -o /usr/share/keyrings/ros-archive-keyring.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros/ubuntu focal main" \
       > /etc/apt/sources.list.d/ros1-latest.list \
    && apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake git python3-pip python3-dev libeigen3-dev \
        ros-noetic-pinocchio ros-noetic-pybind11-catkin ros-noetic-urdf ros-noetic-xacro ros-noetic-tf \
        ros-noetic-geometry-msgs ros-noetic-sensor-msgs \
    && rm -rf /var/lib/apt/lists/*

# Python 3.8 (as in the README): newest versions before the tag ral-revisions (30 April 2024) that support it.
# requirements.txt asks for matplotlib>=3.8.2 and scipy>=1.11.4, which need Python 3.9.
# jax, jaxlie and pymanopt are left out: only a hardware calibration script uses them.
# pyb_utils brings the desktop build of OpenCV, which needs libGL: replaced by the headless one.
RUN python3 -m pip install --no-cache-dir "pip==23.1.2" \
    && python3 -m pip install --no-cache-dir --ignore-installed "PyYAML==6.0.1" \
    && python3 -m pip install --no-cache-dir \
        "numpy==1.24.4" "scipy==1.10.1" "matplotlib==3.7.5" "seaborn==0.13.2" "ipython==8.12.3" \
        "pybullet==3.2.6" "pyb_utils==2.2.1" "xacrodoc==0.3.0" "spatialmath-python==1.1.9" \
        "osqp==0.6.5" "qpsolvers==4.3.2" "proxsuite==0.6.3" "tqdm==4.66.2" "pytest==8.1.1" \
    && python3 -m pip uninstall -y opencv-python \
    && python3 -m pip install --no-cache-dir --no-deps "opencv-python-headless==4.9.0.80"

# The authors' PyBullet with coupled friction constraints (bulletphysics/bullet3 pull request 4539), built with the
# options of build_cmake_pybullet_double.sh. The unpatched PyBullet of pip stays installed; run_demo.sh selects this
# one with PYTHONPATH.
ARG BULLET_REF=36ab535c73084886bfcb0e67aeab9f03aa27e54b
RUN set -e; git init -q /tmp/bullet3; cd /tmp/bullet3; \
    git fetch -q --depth 1 https://github.com/adamheins/bullet3 "$BULLET_REF"; git checkout -q FETCH_HEAD; \
    mkdir build_cmake; cd build_cmake; \
    cmake -DBUILD_PYBULLET=ON -DBUILD_PYBULLET_NUMPY=ON -DUSE_DOUBLE_PRECISION=ON -DBT_USE_EGL=ON \
        -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3 ..; \
    make -j3 pybullet; \
    mkdir -p /opt/pybullet_patched; cp -L examples/pybullet/pybullet.so /opt/pybullet_patched/; \
    find . -name '*.so*' -not -name 'pybullet.so*' -exec cp -P -t /opt/pybullet_patched/ {} +; \
    echo /opt/pybullet_patched > /etc/ld.so.conf.d/pybullet_patched.conf; ldconfig; \
    cp -r ../examples/pybullet/gym/pybullet_data /opt/pybullet_patched/; \
    cd /; rm -rf /tmp/bullet3

RUN useradd -m -u 1000 pusher && mkdir -p /out && chown pusher:pusher /out
USER pusher
WORKDIR /home/pusher/catkin_ws

# last commit of mobile_manipulation_central before the tag ral-revisions (four runs with f3cf470 of December 2025 were identical)
ARG MMC_REF=f33ff065df9f244ab2ed6bf7ff8d7976f5ba15c1
RUN set -e; git init -q src/mobile_manipulation_central; cd src/mobile_manipulation_central; \
    git fetch -q --depth 1 https://github.com/learnsyslab/mobile_manipulation_central "$MMC_REF"; \
    git checkout -q FETCH_HEAD; rm -rf docs .git

COPY --chown=pusher:pusher CMakeLists.txt package.xml setup.py src/force_push/
COPY --chown=pusher:pusher config src/force_push/config
COPY --chown=pusher:pusher scripts src/force_push/scripts
COPY --chown=pusher:pusher src src/force_push/src
COPY --chown=pusher:pusher test src/force_push/test
COPY --chown=pusher:pusher urdf src/force_push/urdf
RUN . /opt/ros/noetic/setup.sh && catkin_make -j3 -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3

COPY --chown=pusher:pusher docker/run_demo.sh docker/run_sim.py docker/evaluate.py docker/common.py \
    docker/paper_fig6_fig7.npz docker/paper_fig8_fig9.csv /home/pusher/demo/
# mobile_manipulation_central imports pinocchio, which its ROS package installs in site-packages
ENV PYTHONPATH=/opt/ros/noetic/lib/python3.8/site-packages
ENV MPLBACKEND=Agg PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /home/pusher/demo
CMD ["./run_demo.sh"]
