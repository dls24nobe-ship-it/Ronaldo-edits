# Media rights checklist

This project is a discovery and editing tool, not a license-clearing service.

## Search order
1. YouTube (first priority; API search only)
2. Wikimedia Commons
3. Openverse
4. Pexels
5. Pixabay
6. Internet Archive

## Before using any clip
- Open the original source page and identify the actual rights holder.
- Confirm that the exact clip is licensed for the intended use, including commercial use if monetization is planned.
- Check attribution, share-alike, modification, territory, duration and other license conditions.
- For recognizable people, match footage, stadium broadcasts, logos and event recordings, separately consider publicity, broadcast, trademark and event rights.
- Save the source URL, creator, license name, license URL, date checked and evidence of permission in the private rights record.
- If any part is uncertain, do not place the file in `approved_clips/`.

## YouTube
The Creative Commons filter is a search filter, not proof that the uploader owns the underlying footage or can license it. The project intentionally does not download YouTube videos. Use YouTube clips only when the uploader/rightsholder has clearly granted the necessary permission and you obtain the file through an authorized method.

## Stock and open-license libraries
A provider's general license does not automatically clear every recognizable person, logo, broadcast, or third-party element in a clip. Check the current license and the asset-specific restrictions.

## Rendering gate
Only entries with `rights_status` equal to `owned`, `licensed`, or `permission_granted` are eligible for rendering. All discovery candidates remain `REVIEW_REQUIRED` until a human checks them. Never commit API keys, OAuth tokens, or private permission documents to this public repository.
