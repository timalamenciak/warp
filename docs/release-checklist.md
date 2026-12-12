# Release checks

- Run `make all` and `python scripts/check_profiles.py --require`; an optional
  ROBOT skip is not a profile-validation pass.
- Run the portable build when changing the task runner or Windows support.
- Check authored examples and positive fixtures for unresolved ontology terms.
- Review generated proposition/strategy/project IDs and update references only
  when the identity inputs actually changed. Preserve upstreamed local IRIs.
- Review the committed projection report, terminology report and generated RDF.
- Confirm the schema version matches templates, relations and example versions.
- Review all five HTML pages at phone width and in light and dark mode. Check
  their field names, enums, rule versions, commands and links against the code.
- Confirm release notes distinguish implemented schema features, synthetic
  examples, consumer prototypes and external deployment/approval dependencies.
- Obtain the separately identified scientific/governance decisions before
  production use. A schema release does not approve a scientific policy or
  authorize access to community-held knowledge.
