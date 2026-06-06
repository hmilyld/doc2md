#!/bin/bash
# ============================================================
# DOC2MD — Docker Hub 发布脚本
# ============================================================
# 用法:
#   ./publish.sh              # 构建 + 推送 latest
#   ./publish.sh v1.0.0       # 构建 + 推送指定版本标签
#   ./publish.sh latest v1.0  # 同时推送多个标签
# ============================================================

set -euo pipefail

IMAGE_NAME="hmilyld/doc2md"
VERSIONS=("${@:-latest}")

echo "🔨 构建 Docker 镜像..."
docker build -t "${IMAGE_NAME}:latest" .

echo ""
echo "🏷️  打标签..."
for tag in "${VERSIONS[@]}"; do
    if [ "$tag" != "latest" ]; then
        docker tag "${IMAGE_NAME}:latest" "${IMAGE_NAME}:${tag}"
        echo "   ✓ ${IMAGE_NAME}:${tag}"
    fi
done
echo "   ✓ ${IMAGE_NAME}:latest"

echo ""
echo "🚀 推送到 Docker Hub..."
for tag in "${VERSIONS[@]}"; do
    docker push "${IMAGE_NAME}:${tag}"
    echo "   ✓ pushed ${IMAGE_NAME}:${tag}"
done

echo ""
echo "✅ 发布完成！"
echo ""
echo "📋 使用方法:"
echo "   docker run -d -p 8000:8000 ${IMAGE_NAME}:latest"
echo ""
echo "   或使用 docker-compose:"
echo "   docker-compose up -d"
echo ""
echo "🌐 访问: http://localhost:8000"
