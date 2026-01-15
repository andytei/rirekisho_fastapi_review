#!/bin/bash
# Test upload script for rirekisho_fastapi_review_v2
# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color
echo -e "${YELLOW}Testing resume upload...${NC}"
# Check if test file exists
if [ ! -f "test-resume.xlsx" ]; then
echo -e "${RED}Error: test-resume.xlsx not found!${NC}"
echo "Please place test-resume.xlsx in the current directory."
exit 1
fi
# Upload the file
echo -e "${YELLOW}Uploading test-resume.xlsx...${NC}"
RESPONSE=$(curl -s -X POST \
http://localhost:8000/ingest \
-F "file=@test-resume.xlsx" \
-H "Accept: application/json")
echo -e "${GREEN}Response:${NC}"
echo "$RESPONSE" | jq '.' 2>/dev/null || echo "$RESPONSE"
# Extract draft_id and review_url
DRAFT_ID=$(echo "$RESPONSE" | jq -r '.draft_id' 2>/dev/null)
REVIEW_URL=$(echo "$RESPONSE" | jq -r '.review_url' 2>/dev/null)
if [ "$DRAFT_ID" != "null" ] && [ -n "$DRAFT_ID" ]; then
echo -e "\n${GREEN}✓ Upload successful!${NC}"
echo -e "Draft ID: ${YELLOW}$DRAFT_ID${NC}"
echo -e "Review URL: ${YELLOW}http://localhost:8000$REVIEW_URL${NC}"
# Show logs
echo -e "\n${YELLOW}Checking application logs for debug info...${NC}"
sleep 2
docker-compose logs app 2>&1 | grep -E "DEBUG|WARNING|ERROR" | tail -20
# Check the draft file
echo -e "\n${YELLOW}Checking draft file...${NC}"
if [ -f "data/drafts/${DRAFT_ID}.json" ]; then
echo -e "${GREEN}Draft file contents:${NC}"
cat "data/drafts/${DRAFT_ID}.json" | jq '.raw_json' 2>/dev/null || cat "data/drafts/${DRAFT_ID}.json"
else
echo -e "${RED}Draft file not found in data/drafts/${NC}"
fi
else
echo -e "\n${RED}✗ Upload failed!${NC}"
echo -e "\n${YELLOW}Checking application logs...${NC}"
docker-compose logs app 2>&1 | tail -30
fi