# Publishing ZedyKeys

1. Set the version in packaging/deb/DEBIAN/control and update the README examples. Commit the changes and push the branch.
2. For a test build, use Actions → Release packages → Run workflow on the branch. Check the release-verified artifact. Branch runs do not publish or create releases.
3. Tag the tested commit with a matching version, for example `git tag v0.9.6`, then `git push origin v0.9.6`. The tag workflow verifies the version, tests the packages and creates a draft with four downloads and SHA-256 checksums in the release notes.
4. Check the draft, third-party notices and redistribution terms, source availability, and the intended project license. Test the four packages with real audio and MIDI devices. Edit the release notes as needed, then select **Publish release**.

An existing release is never overwritten. This workflow needs GitHub Actions enabled and permission for the final job to write repository contents. Untagged pushes to main keep the existing Windows portable build.
